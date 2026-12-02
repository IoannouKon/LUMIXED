#!/usr/bin/env python3
"""Audit completeness, summarize measured data, plot and optionally package evidence."""
import sys
sys.dont_write_bytecode=True
import argparse,csv,hashlib,json,math,os,pathlib,re,tarfile,time
from prepare import ROOT,CY,L,E,RAW,CACHE,REFS,sha,save,snapshot
os.environ.update(MPLCONFIGDIR=str(CACHE/'matplotlib'),XDG_CACHE_HOME=str(CACHE/'xdg'),TMPDIR=str(CACHE/'tmp'))

def table(path,rows):
 if not rows:return
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with path.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys,lineterminator='\n');w.writeheader();w.writerows(rows)
def read(path):return list(csv.DictReader(path.open()))
def normalize(text):
 # Remove comments and irrelevant source diagnostics, not functional expressions.
 text=re.sub(r'/\*.*?\*/','',text,flags=re.S);text=re.sub(r'//[^\n]*','',text)
 text=text.replace('connected at chipyard/generators/','connected at generators/')
 return re.sub(r'\s+','',text)
def compatibility(configs):
 rows=[];reportroot=pathlib.Path('/home/kioannou/artifacts/gemmini_baseline_id8_ppa_20261125')
 for c in configs:
  d=c['array'];ids=c['ids_per_read_write_pool'];record=dict(configuration=c['configuration'],archived_id8_array=d,ids=ids,FP_bits=32,W_bits=8,WS=True,SP_KiB=32,ACC_KiB=4,acc_read_small_width=False,has_dw_convs=False)
  manifest=reportroot/f'rtl/gemmini_baseline_{d}x{d}_fp32_w8_id8.json'
  if manifest.exists():
   old=json.loads(manifest.read_text());src=old.get('sources',[])
   current=next(iter((CACHE/'build'/c['configuration']).glob('generated-src/**/Gemmini.sv')),None)
   prior=next((pathlib.Path(p) for p in src if pathlib.Path(p).name=='Gemmini.sv'),None)
   record.update(archived_manifest_sha256=sha(manifest),matched_id8_parameters=ids==8)
   if prior and prior.exists() and current:
    record.update(gemmini_top_normalized_equal=normalize(prior.read_text())==normalize(current.read_text()),current_top_sha256=sha(current),archived_top_sha256=sha(prior))
    def module_map(paths):
     result={}
     for path in paths:
      if not path.exists():continue
      for block in re.finditer(r'(?ms)^\s*module\s+(\w+)\b.*?^\s*endmodule\b[^\n]*',path.read_text()):result[block[1]]=(path,block[0])
     return result
    oldmap=module_map([pathlib.Path(p) for p in src if pathlib.Path(p).suffix in ['.sv','.v']])
    newmap=module_map([p for p in current.parent.iterdir() if p.suffix in ['.sv','.v']])
    def closure(mapping):
     used=set();todo=['Gemmini']
     while todo:
      name=todo.pop()
      if name in used:continue
      used.add(name);body=re.sub(r'/\*.*?\*/|//[^\n]*','',mapping[name][1],flags=re.S)
      todo.extend((set(re.findall(r'\b[A-Za-z_]\w*\b',body)) & set(mapping))-used)
     return used
    old_used=closure(oldmap);new_used=closure(newmap);used=old_used|new_used
    diffs=[n for n in sorted(used) if n not in oldmap or n not in newmap or normalize(oldmap[n][1])!=normalize(newmap[n][1])]
    record.update(reachable_module_count=len(old_used),current_reachable_module_count=len(new_used),normalized_reachable_differences=len(diffs))
    save(E/('ppa_module_comparison_'+c['configuration']+'.json'),dict(reachable_modules=sorted(used),reference_reachable_modules=sorted(old_used),current_reachable_modules=sorted(new_used),different=diffs,scope='Module-body closure including definitions inside shared memory .v file; comment/whitespace and assertion source-root prefix normalized; not formal equivalence'))
  record['qualification']='ID8 baseline parameters/source family match; inspect module equality; no fresh PPA' if ids==8 else 'No matched PPA: ID16 changes DMA queues; old ID16 comparison also used different acc_read_small_width/has_dw_convs'
  rows.append(record)
 table(E/'cycle_ppa_compatibility.csv',rows);return rows

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--allow-partial',action='store_true');ap.add_argument('--package',action='store_true');a=ap.parse_args()
 configs=json.loads((E/'configurations.json').read_text());expected={(c['configuration'],p) for c in configs for p in ['Q','K_V','O','GATE_UP','DOWN']}
 rows=[];bad=[];smokes=[]
 for kind,dest in [('cases',rows),('smoke',smokes)]:
  for p in sorted((RAW/kind).glob('*/*/result.json')):
   r=json.loads(p.read_text());folder=p.parent
   if r.get('result')=='PASS':
    try:
     assert r['simulator_exit']==0 and r['guards']=='PASS' and r['arithmetic_mismatches']==0
     assert sha(folder/'output.bin')==r['output_sha256']
     assert (folder/'output.bin').read_bytes()==(folder/'tiled_reference.bin').read_bytes()
     assert r['controller_active']==sum(r[k] for k in ['ld_only','st_only','ex_only','ld_st','ld_ex','st_ex','ld_st_ex'])
     assert r['elements']==4*r['N'] and r['bit_exact_tiled_matches']==r['elements']
     for key,name in [('firmware_sha256','test.riscv'),('x_sha256','x.bin'),('w_row_sha256','w.bin')]:assert r['key'][key]==sha(folder/name)
    except Exception as ex:r['result']='AUDIT_FAIL';r['audit_error']=str(ex)
   if r['result']!='PASS':bad.append(dict(path=str(p),error=r.get('error',r.get('audit_error','failed'))))
   dest.append(r)
 got={(r['configuration'],r['projection']) for r in rows if r['result']=='PASS'};missing=sorted(expected-got);unexpected=sorted(got-expected)
 flat=[{k:v for k,v in r.items() if not isinstance(v,(dict,list))} for r in rows]
 table(E/'matmul_cycles.csv',flat);table(E/'numerical_validation.csv',[{k:r.get(k) for k in ['configuration','projection','result','elements','bit_exact_tiled_matches','arithmetic_mismatches','exact_math_bit_matches','max_absolute_error','max_relative_error','rmse','relative_l2','max_ulp_error','unexpected_nonfinite','guards','simulator_exit']} for r in rows])
 estimates=[]
 for c in configs:
  group=[r for r in rows if r['configuration']==c['configuration'] and r['result']=='PASS']
  if {r['projection'] for r in group}!=set(p for _,p in expected):continue
  assert sum(r['occurrences'] for r in group)==196
  estimates.append(dict(configuration=c['configuration'],array=c['array'],DMA_ID=c['ids_per_read_write_pool'],W=8,FP_bits=32,calls=196,projections=5,**{k:sum(r['occurrences']*r[k] for r in group) for k in ['controller_active','invocation','setup','ld_only','st_only','ex_only','ld_st','ld_ex','st_ex','ld_st_ex','execute_active']}))
 table(E/'weighted_196_projection_cycles.csv',estimates)
 ids=[]
 for d in [4,8]:
  g={r['DMA_ID']:r for r in estimates if r['array']==d}
  if set(g)=={8,16}:ids.append(dict(array=d,id8_active=g[8]['controller_active'],id16_active=g[16]['controller_active'],active_speedup_id16_vs_id8=g[8]['controller_active']/g[16]['controller_active'],active_reduction_percent=100*(1-g[16]['controller_active']/g[8]['controller_active']),id8_invocation=g[8]['invocation'],id16_invocation=g[16]['invocation']))
 table(E/'gemmini_id8_vs_id16.csv',ids)
 l8=ROOT/'research/publication-cycle-validation/verification/PUBLICATION_CYCLE_VALIDATION';l16=ROOT/'research/id16-publication-evaluation/verification/ID16_PUBLICATION_EVALUATION'
 lum=read(l8/'weighted_projection_cycles.csv')
 id16=read(l16/'id16_projection_cycles.csv')
 for key in sorted({tuple(r[k] for k in ['B','RF','YS','W','scaling']) for r in id16}):
  group=[r for r in id16 if tuple(r[k] for k in ['B','RF','YS','W','scaling'])==key]
  assert len(group)==5 and sum(int(r['occurrences']) for r in group)==196
  lum.append(dict(zip(['B','RF','YS','W','scaling'],key),DMA_ID=16,cases=5,calls=196,**{k:sum(int(r['occurrences'])*int(r[k]) for r in group) for k in ['total','load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select']},boundary='Rocket controller-active; existing Chipyard memory; no +dramsim'))
 table(E/'lumixed_publication_projection_cycles.csv',lum)
 equal=[];cross=[]
 for x in lum:
  if x['scaling']!='OFF':continue # no false equivalence with a scaled mathematical operation
  for g in estimates:
   if int(x['DMA_ID'])!=g['DMA_ID']:continue
   rr=dict(lumixed=f'B{x["B"]}/RF{x["RF"]}/YS{x["YS"]}/ID{x["DMA_ID"]}',gemmini=g['configuration'],lumixed_weight_bits=int(x['W']),gemmini_weight_bits=8,scaling='OFF',lumixed_active_cycles=int(x['total']),gemmini_active_cycles=g['controller_active'],gemmini_invocation_cycles=g['invocation'],active_ratio_gemmini_over_lumixed=g['controller_active']/int(x['total']),invocation_over_lumixed_active=g['invocation']/int(x['total']),precision_scope='equal FP32/W8 precision; different accumulation rounding' if x['W']=='8' else 'cross precision; different quantized weight values; not an equal numerical workload',boundary_qualification='controller-active definitions differ; invocation separately reported; dependency assembly differs')
   (equal if x['W']=='8' else cross).append(rr)
 table(E/'lumixed_vs_gemmini_w8.csv',equal);table(E/'cross_precision_w4_w2_vs_gemmini_w8.csv',cross)
 individual=[];per=[*read(l8/'rounded_publication_cycles.csv'),*read(l16/'id16_projection_cycles.csv')]
 for x in per:
  if x['scaling']!='OFF' or x['W']!='8':continue
  for g in rows:
   if g['result']!='PASS' or g['DMA_ID']!=int(x['DMA_ID']) or (g['K'],g['N'])!=(int(x['K']),int(x['N'])):continue
   individual.append(dict(lumixed=f'B{x["B"]}/RF{x["RF"]}/YS{x["YS"]}/ID{x["DMA_ID"]}',gemmini=g['configuration'],projection=g['projection'],lumixed_active=int(x['total']),gemmini_active=g['controller_active'],gemmini_invocation=g['invocation'],ratio_gemmini_active_over_lumixed=g['controller_active']/int(x['total'])))
 table(E/'per_projection_lumixed_vs_gemmini.csv',individual)
 table(E/'configurations.csv',configs);compat=compatibility(configs)
 preserved=snapshot()==json.loads((ROOT/'original-preservation.json').read_text())
 summary=dict(expected=20,completed=len(rows),passed=len(got),missing=missing,unexpected=unexpected,failures=bad,smoke_passed=sum(r['result']=='PASS' for r in smokes),smoke_total=len(smokes),elements=sum(r.get('elements',0) for r in rows),bit_exact_tiled_matches=sum(r.get('bit_exact_tiled_matches',0) for r in rows),original_checkout_unchanged=preserved,production_RTL_modified=False,vivado_executed=False,timestamp=time.time(),status='COMPLETE' if not missing and not unexpected and len(rows)==20 and not bad and preserved else 'INCOMPLETE')
 save(E/'completion_summary.json',summary)
 lines=['# Gemmini publication validation','',f'**{summary["passed"]}/20 full GEMMs PASS; {summary["bit_exact_tiled_matches"]:,}/{summary["elements"]:,} outputs match independent tiled FP32 arithmetic. Status: {summary["status"]}.**','', 'No missing configuration is extrapolated. All primary cycles are freshly measured in Verilator; historical firmware is replayed byte-for-byte, not historical cycle values. Large original logs, firmware, fixtures and output bytes remain outside Git under `raw/` with checksums.','', '## Fixed configurations and numerical contract','', 'Edited Gemmini upstream 8c3f9923a44a2fe2c7930587be297d6d4f8c09ca plus the 16 archived edited sources. Four points: arrays 4×4/8×8 × ID8/ID16; WS only, SP32 KiB, ACC4 KiB, 64-bit DMA, maximum 64-byte transactions, acc_read_small_width=false, has_dw_convs=false, no scales/bias/nonlinear functions. Only array size and IDs vary. ID8 follows the archived baseline-compatible family; ID16 deliberately retains the same other settings.','', 'All activations/outputs FP32 and weights signed INT8. The PE rounds multiplication to FP32 RNE, then adds in FP32 RNE; DIM-wide tile partials retire into FP32 accumulator memory. This differs from LUMIXED bank-fragment rounding and exact accumulation. The fixtures are synthetic dyadic values q/4096, |q|≤4096. DIM≤8 proves each PE product and tile sum is exactly representable. Independent integer arithmetic then RNE-rounds every ascending-K tile accumulator addition; all output bits must match. Also report differences versus the single-rounded mathematical dot product. This specialization is asserted and is not a general arbitrary-distribution FP32 model. No LLM inference-quality claims.','', 'The same numerical X/W8 values are verified against every relevant ID8 and ID16 rounded publication row. Gemmini weights are row-major; LUMIXED weights are column-major. ELF symbols are extracted independently to prove the replayed program contains those bytes. Both ID variants of an array use identical firmware and inputs, avoiding host-layout changes within the DMA comparison. Embedded HTIF soft-float runtime is restored with the archived self-contained firmware; the old missing /tmp link-time runtime is not silently replaced or ABI-converted.','', '## Measurement and dependency limits','', 'Both suites use Rocket/Chipyard SimDRAM mm_magic, no +dramsim. Gemmini 64-bit DMA supports 64-byte transactions and separate read/write ID pools; LUMIXED has one shared pool. Equal ID labels do not imply equal concurrency. LUMIXED request sizes/arbiter are architectural differences, not modified to force parity.','', 'Gemmini invocation uses rdcycle around setup, accelerator loop commands and final fence; setup is also recorded. Controller-active is the union of seven exclusive load/store/execute busy combinations. execute_active and derived busy counters overlap and must not be added. LUMIXED total is its FSM load_x + generate_brams + load_w_and_select + store_o and excludes host invocation. These boundaries are reported, not asserted identical. No physical speedup is inferred from cycle ratios without matching clocks.','', 'The available base generator JAR differs from the publication dependency SHA. Its actual hash was checked against archived PPA provenance; all edited Gemmini and frozen LUMIXED classes were recompiled with the recorded Scala/Chisel plugin. Tapeout, Scala, Verilator and GCC dependency hashes are checked. Configuration/memory-model labels match, but full dependency binary identity with publication LUMIXED simulations is NOT established. The host C++ compiler is GCC 13.2.0 here versus 15.3.0 in the publication dependency manifest; actual tool paths, versions and hashes are preserved in host_tool_versions.json. See classpath_qualification.json and dependency_manifest.json; this limitation remains on cross-accelerator ratios. No compatible historical cycle reuse is claimed.','', '## Weighted 196-projection estimates','', '28 Q + 56 KV + 28 O + 56 Gate/Up + 28 Down. R=4 throughout. Attention, RoPE, normalization, activation and vocabulary head excluded.','', '| Gemmini | Controller-active cycles | Invocation cycles | Setup cycles |','|---|---:|---:|---:|']
 for r in estimates:lines.append(f'| {r["configuration"]} | {r["controller_active"]:,} | {r["invocation"]:,} | {r["setup"]:,} |')
 lines+=['','## Equal-precision unscaled W8 comparison','','Ratio = Gemmini controller-active / LUMIXED controller-active. Above 1 means fewer LUMIXED cycles within the documented, different boundaries. Cross-precision ratios are in a separate CSV and do not establish equal-quality performance. Scaled LUMIXED records are preserved as context in lumixed_publication_projection_cycles.csv, but no scale-OFF Gemmini equivalence is claimed.','','| LUMIXED | Gemmini | Ratio |','|---|---|---:|']
 for r in equal:lines.append(f'| {r["lumixed"]} | {r["gemmini"]} | {r["active_ratio_gemmini_over_lumixed"]:.4f} |')
 lines+=['','## PPA compatibility','','ID8 configurations preserve baseline-compatible parameters and archived edited source bytes. Normalized top checks are recorded where local archived RTL exists. No Vivado was run. Existing ID8 U250 results are bare-core OOC reports with boundary hold failures, not clock closure. ID16 changes queues and has no matched PPA in this configuration family; old ID16 results cannot be transferred silently. See cycle_ppa_compatibility.csv.','','## Reproduction','','```bash',f'cd {E}','bash run_all.sh start  # detached, resumes validated cases','bash run_all.sh status  # only when requested',f'{TOOLS_PY()} finalize.py --package','```','','Raw archive and checksum paths are recorded in raw_archive.json after packaging. Required tool/JAR hashes, source revisions, configurations, commands and complete inputs accompany the evidence. Run preparation in a fresh workspace and provide the pinned Chipyard submodules and recorded generator dependencies; cached artifacts are never assumed interchangeable. No commit/push/merge is automatic.','','## Failures and missing cases','',json.dumps(dict(missing=missing,failures=bad),indent=2)]
 (E/'RESULTS.md').write_text('\n'.join(lines)+'\n')
 (E/'README.md').write_text('# Gemmini publication validation\n\nStart with [RESULTS.md](RESULTS.md) and completion_summary.json. Scripts prepare, resume, verify and finalize real Verilator measurements. No Vivado action is included.\n\nRaw evidence: '+str(RAW)+'\n\nReproduce/resume: `bash run_all.sh start`. Package only a complete validated sweep: `'+TOOLS_PY()+' finalize.py --package`.\n')
 if estimates:
  import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
  plt.rcParams.update({'font.size':14,'axes.titlesize':16,'axes.labelsize':14,'legend.fontsize':12,'pdf.fonttype':42,'ps.fonttype':42})
  figs=E/'figures';figs.mkdir(exist_ok=True)
  fig,ax=plt.subplots(figsize=(11,6));names=[r['configuration'].replace('gemmini_','') for r in estimates];xx=list(range(len(names)))
  ax.bar([x-.18 for x in xx],[r['controller_active']/1e6 for r in estimates],.36,label='Controller-active');ax.bar([x+.18 for x in xx],[r['invocation']/1e6 for r in estimates],.36,label='Invocation')
  ax.set_xticks(xx,names);ax.set_ylabel('196-projection cycles (millions)');ax.set_title('Edited Gemmini FP32 × W8 — synthetic Qwen shapes');ax.legend();ax.grid(axis='y',alpha=.25);ax.set_axisbelow(True);fig.tight_layout()
  for ext in ['pdf','svg','png']:fig.savefig(figs/f'gemmini_cycles.{ext}',dpi=220)
  plt.close(fig)
  if equal:
   fig,ax=plt.subplots(figsize=(13,7));labels=[r['lumixed']+' vs '+r['gemmini'].replace('gemmini_','') for r in equal];ax.barh(range(len(equal)),[r['active_ratio_gemmini_over_lumixed'] for r in equal]);ax.axvline(1,color='black',linestyle='--');ax.set_yticks(range(len(equal)),labels,fontsize=10);ax.set_xlabel('Gemmini active / LUMIXED active (different documented boundaries)');ax.grid(axis='x',alpha=.2);fig.tight_layout()
   for ext in ['pdf','svg','png']:fig.savefig(figs/f'w8_cycle_ratios.{ext}',dpi=220)
   plt.close(fig)
 # Recompute references/raw-counter checks and refresh the publication interpretation; never runs a simulator.
 if (E/'review_publication.py').exists():
  from review_publication import audit
  audit()
 # File-level hashes, including raw failed attempts; no raw artifact overwritten.
 checks={str(p.relative_to(RAW)):sha(p) for p in RAW.rglob('*') if p.is_file()};save(E/'raw_evidence_sha256.json',checks)
 if summary['status']!='COMPLETE' and not a.allow_partial:raise SystemExit('INCOMPLETE: '+json.dumps(summary))
 if a.package:
  assert summary['status']=='COMPLETE'
  signature=hashlib.sha256(json.dumps(checks,sort_keys=True).encode()).hexdigest()
  archive=ROOT/'gemmini-publication-raw.tar.gz'
  previous=json.loads((E/'raw_archive.json').read_text()) if (E/'raw_archive.json').exists() else {}
  if archive.exists() and previous.get('raw_signature')!=signature:archive=ROOT/('gemmini-publication-raw-'+time.strftime('%Y%m%d_%H%M%S')+'.tar.gz')
  if not archive.exists():
   with tarfile.open(archive,'w:gz',compresslevel=2) as t:t.add(RAW,arcname='raw');t.add(ROOT/'logs',arcname='logs')
  save(E/'raw_archive.json',dict(path=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,raw_signature=signature))
  package=ROOT/'gemmini-publication-compact.tar.gz'
  with tarfile.open(package,'w:gz') as t:t.add(E,arcname='verification/GEMMINI_PUBLICATION_VALIDATION',filter=lambda i:None if '__pycache__' in i.name or i.name.endswith(('/status.json','/prepared.json')) else i)
  save(ROOT/'package_summary.json',dict(compact=str(package),compact_sha256=sha(package),raw=str(archive),raw_sha256=sha(archive),complete=True))
 print(json.dumps(summary,indent=2))
def TOOLS_PY():return '/home/kioannou/chipyard_1.13.0/.conda-env/bin/python'
if __name__=='__main__':main()
