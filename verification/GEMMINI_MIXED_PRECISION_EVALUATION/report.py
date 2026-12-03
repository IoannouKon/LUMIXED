import sys
sys.dont_write_bytecode=True
from common import *
import csv,tarfile

def csvread(p):return list(csv.DictReader(p.open())) if p.exists() else []
def csvwrite(p,rs):
 p.parent.mkdir(parents=True,exist_ok=True);keys=list(dict.fromkeys(k for r in rs for k in r)) or ['configuration','status']
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys,lineterminator='\n');w.writeheader();w.writerows(rs)
def flat(r):return {k:v for k,v in r.items() if not isinstance(v,(dict,list))}
def summarize(package=False):
 records=[json.loads(p.read_text()) for p in (RAW/'cases').glob('*/*/result.json')];reuse=json.loads((E/'w8_reuse.json').read_text()) if (E/'w8_reuse.json').exists() else {}
 for name,proof in reuse.items():
  if not proof.get('compatible'):continue
  for p in (BASE/'raw/cases'/name).glob('*/result.json'):
   old=json.loads(p.read_text());assert old['result']=='PASS' and sha(p.parent/'output.bin')==old['output_sha256']
   r=dict(old);r.update(configuration=f'G{old["array"]}{old["array"]}_W8_ID{old["DMA_ID"]}',weight_bits=8,calls=old['occurrences'],bit_mismatches=old['arithmetic_mismatches'],evidence_origin='REUSED_92490c3',source_configuration=name);records.append(r)
 units={str(p.parent.relative_to(RAW)):json.loads(p.read_text()) for p in (RAW/'units').glob('*/complete.json')}
 save(E/'unit_validation.json',units)
 save(E/'input_manifest.json',{p.parent.name:json.loads(p.read_text()) for p in (CACHE/'fixtures').glob('*/metadata.json')})
 dest=E/'verification_logs';dest.mkdir(exist_ok=True)
 for p in (RAW/'units').glob('*/verification.log'):shutil.copy2(p,dest/(p.parent.name+'.log'))
 for p in (RAW/'smoke').glob('*/*/result.json'):
  d=dest/p.parent.parent.name;d.mkdir(exist_ok=True);shutil.copy2(p,d/(p.parent.name+'.json'))
 for r in records:
  if r['weight_bits']==8 and r['configuration'].startswith('gemmini_'):
   r['source_configuration']=r['configuration'];r['configuration']=f'G{r["array"]}{r["array"]}_W8_ID{r["DMA_ID"]}';r['evidence_origin']='FRESH_W8_ENVIRONMENT_REGRESSION'
 records=sorted(records,key=lambda r:(r['array'],-r['weight_bits'],r['DMA_ID'],r['projection']));csvwrite(E/'verilator_results.csv',[flat(r) for r in records])
 estimates=[]
 for name in sorted({r['configuration'] for r in records}):
  group=[r for r in records if r['configuration']==name and r['result']=='PASS']
  if len(group)!=5:continue
  assert sum(r['calls'] for r in group)==196
  x=group[0];estimates.append(dict(configuration=name,array=x['array'],weight_bits=x['weight_bits'],DMA_ID=x['DMA_ID'],calls=196,**{k:sum(r['calls']*int(r[k]) for r in group) for k in ['controller_active','invocation','setup','ld_only','st_only','ex_only','ld_st','ld_ex','st_ex','ld_st_ex','execute_active']},weight_DMA_bytes=sum(r['calls']*r['weight_bytes'] for r in group) if all('weight_bytes'in r for r in group) else '',traffic_status='observed passive native TL monitor' if all('weight_bytes'in r for r in group) else 'not archived; do not infer measured traffic'))
 csvwrite(E/'weighted_projection_cycles.csv',estimates)
 hardware=[json.loads(p.read_text()) for p in (RAW/'hardware').glob('*/result.json')]
 oldhw=ROOT/'references/final-vivado/Hardware_Estimation/JSA_FINAL_EVALUATION/results.csv'
 for r in csvread(oldhw):
  if r['case_id'] not in ['C1','C2','C3','C4']:continue
  label=r['label'];proof=reuse.get(label)
  if not proof or not proof.get('core_compatible',proof['compatible']):continue
  dim=4 if '4x4' in label else 8;ids=16 if 'id16' in label else 8
  hardware.append(dict(configuration=f'G{dim}{dim}_W8_ID{ids}',array=dim,weight_bits=8,DMA_ID=ids,evidence_origin='REUSED_41f9ca3',source_case=r['case_id'],routed=True,timing_pass=r['timing_pass'],core_luts=r['core_luts'],core_ffs=r['core_ffs'],core_dsps=r['core_dsps'],core_bram18=r['core_bram18'],core_bram36=r['core_bram36'],core_uram=r['core_uram'],core_lutram=r['core_lutram'],wrapper_luts=r['wrapper_luts'],wrapper_ffs=r['wrapper_ffs'],total_power_w=r['power_total_w'],dynamic_power_w=r['power_dynamic_w'],static_power_w=r['power_static_w'],wns_ns=r['wns_ns'],tns_ns=r['tns_ns'],whs_ns=r['whs_ns'],ths_ns=r['ths_ns'],setup_derived_estimate_mhz=r['estimated_fmax_mhz'],blackboxes=r['blackboxes'],runtime_seconds=r['runtime_seconds'],part=r['part'],period_ns=20,power_method='vectorless',stage='post_route'))
 csvwrite(E/'hardware_results.csv',hardware)
 pairs=[];dma=[]
 for r in estimates:
  old=next((x for x in estimates if x['array']==r['array'] and x['DMA_ID']==r['DMA_ID'] and x['weight_bits']==8),None)
  if old:pairs.append(dict(configuration=r['configuration'],W8_active=old['controller_active'],active=r['controller_active'],speedup_vs_W8=old['controller_active']/r['controller_active'],reduction_percent=100*(1-r['controller_active']/old['controller_active'])))
  if r['DMA_ID']==16:
   other=next((x for x in estimates if x['array']==r['array'] and x['DMA_ID']==8 and x['weight_bits']==r['weight_bits']),None)
   if other:dma.append(dict(array=r['array'],weight_bits=r['weight_bits'],ID8_active=other['controller_active'],ID16_active=r['controller_active'],ID16_speedup=other['controller_active']/r['controller_active']))
 csvwrite(E/'precision_comparison.csv',pairs);csvwrite(E/'dma_comparison.csv',dma)
 csvwrite(E/'numerical_validation.csv',[{k:r.get(k) for k in ['configuration','projection','elements','bit_mismatches','exact_math_bit_matches','relative_l2','mae','rmse','max_absolute_error','max_relative_error','max_ulp_error','guards','simulator_exit','result','evidence_origin']} for r in records])
 # Include every compatible LUMIXED geometry, matching weight precision and IDs.
 l8=csvread(ROOT/'references/publication-cycle-validation/verification/PUBLICATION_CYCLE_VALIDATION/weighted_projection_cycles.csv');l16=csvread(ROOT/'references/id16-publication-evaluation/verification/ID16_PUBLICATION_EVALUATION/weighted_196_projection_cycles.csv')
 lum=[dict(r,DMA_ID=8) for r in l8 if r['scaling']=='OFF']
 for r in l16:
  if r['scaling']=='OFF':lum.append(dict(r,DMA_ID=16,total=r['id16_total']))
 comparisons=[]
 for l in lum:
  for g in estimates:
   if int(l['W'])==g['weight_bits'] and int(l['DMA_ID'])==g['DMA_ID']:
    comparisons.append(dict(lumixed=f'B{l["B"]}/RF{l["RF"]}/YS{l["YS"]}/ID{l["DMA_ID"]}',gemmini=g['configuration'],weight_bits=g['weight_bits'],DMA_ID=g['DMA_ID'],lumixed_active=int(l['total']),gemmini_active=g['controller_active'],gemmini_invocation=g['invocation'],cycle_ratio_gemmini_over_lumixed=g['controller_active']/int(l['total']),qualification='Equivalent logical operands/precision; different FP32 association and busy definitions; separate Gemmini DMA pools; no physical speedup inferred'))
 csvwrite(E/'gemmini_vs_lumixed.csv',comparisons)
 compat=[]
 for h in hardware:compat.append(dict(configuration=h['configuration'],simulator_to_PPA_identity='verified core closure' if h.get('evidence_origin')!='REUSED_41f9ca3' else 'normalized W8 closure verified',routed=h.get('routed'),timing_pass=h.get('timing_pass'),scope='RegisteredBoundary native ports; compare LUMIXED RegisteredContext power only with explicit boundary qualification'))
 csvwrite(E/'cycle_ppa_compatibility.csv',compat)
 successes=[r for r in records if r['result']=='PASS'];new=[r for r in records if r['weight_bits']<8];newhw=[h for h in hardware if h.get('evidence_origin')!='REUSED_41f9ca3'];allhw=len(hardware)==12 and len(newhw)>=8
 validation=dict(expected_primary=60,primary_accounted=len(records),primary_passed=len(successes),new_primary=len(new),new_primary_passed=sum(r['result']=='PASS' for r in new),expected_new_primary=40,expected_hardware=12,hardware_accounted=len(hardware),new_hardware_accounted=len(newhw),hardware_routed=sum(str(h.get('routed')).lower()=='true' for h in hardware),all_inputs_verified=len(successes)==60,production_LUMIXED_unchanged=all(sha(p)==sha(CY/'generators/LUMIXED/src/main/scala'/p.name) for p in (L/'src/main/scala').glob('*.scala')),original_checkout_unchanged=snapshot()==json.loads((ROOT/'original-preservation.json').read_text()),status='COMPLETE' if len(successes)==60 and len(new)>=40 and allhw else 'INCOMPLETE')
 save(E/'validation.json',validation)
 method='''FP32 activation/accumulator/output, signed two's-complement W8/W4/W2. PE multiplication rounds RNE to FP32 before an RNE FP32 add. Qwen-shaped primary operands are the exact published synthetic LUMIXED bytes; weights are transposed and packed row-wise only, with each row byte-aligned. Group scaling, bias and nonlinearities are absent. The intended tiled reference uses exact integer dyadic PE products/sums and RNE accumulator addition at ascending K-tile boundaries. Unit tests independently exercise all weight values and FP32 specials with a two-round arbitrary-precision reference. NaN payloads are compared by class in scalar unit tests; matrix benchmarks use finite operands and bitwise outputs. No inference-quality claim.
Controller-active is the union of seven exclusive busy states; invocation includes CPU setup/loop/fence. Neither equals LUMIXED's FSM window exactly. Gemmini has independent read/write DMA pools and up-to-64-byte transactions, LUMIXED a shared pool and its native request sizes. mm_magic is unchanged. W8 firmware is reused; W4/W2 use a freestanding HTIF runtime and identical compiled firmware across IDs, with a different layout/runtime from historical W8. Source dependency JAR/host compiler qualifications from the W8 publication remain. Traffic.sv is a passive simulation-only bind observer, excluded from synthesis. Outstanding-weight/no-response cycles are a memory diagnostic, NOT isolated critical-path stalls. Array utilization is a logical-MAC/nominal-PE-cycle estimate, not observed switching. Missing old W8 traffic counters remain unavailable.
'''
 arch='''W8 is preserved behind compile-time branches, with normalized emitted closure checks before historical reuse. W4 uses a genuine 24x4 integer significand product. W2 uses sign, zero and a one-bit significand shift for -2; it is not ternary-only. IEEE zero/NaN/Inf handling remains before FP32 addition, including Inf*0 invalid. Low-bit PE stationary registers are W_BITS wide. No general FP32 multiplier or new LUT accelerator is introduced.
The existing shared FP32 scratchpad interface has 32-bit lane wires and a fixed loop-controller row namespace. Low-bit weights pass through these existing wires, then are stored in a genuinely W_BITS-wide companion SRAM and sign-extended on read. No 32-bit weight storage slot is used in that companion SRAM. A one-bit-per-row tag selects the FP32 or packed store at the same synchronous latency. Masking, queue backpressure and write arbitration are retained.
Logical SP residency and firmware budgeting remain the original 32KiB slot namespace; no new resident-tile advantage is exploited. Physical storage is explicitly larger: 32KiB FP32 SRAM + 4KiB W4 or 2KiB W2 packed SRAM + 2048/1024 row-tag bits for 4x4/8x8, plus the unchanged ACC4KiB. This is an honest interface-compatible implementation, not a fully capacity-reclaimed unified packed SRAM. A deeper address/allocator redesign could improve residency and is outside this version. All extra resources are included in PPA.
'''
 limits='''Narrow precision does not increase scalar products per PE per cycle. DMA, normalization, FP32 accumulation and control can dominate. Do not promise resource/cycle savings before actual reports. W8 resources are not summed across specialized alternatives. LUMIXED runtime W2/W4/W8 is one implementation; Gemmini uses separate compile-time points.
C1-C4 wrapper/clock/flow is reused, with path relocation and retention/black-box/report assertions only. New PPA must consume byte-identical tested core RTL. 50MHz/20ns U250/Vivado2023.2, one implementation/two threads, default vectorless power. Setup-derived Fmax is an estimate, not a frequency sweep or board measurement. Timing failure is distinct from routing failure. LUMIXED context and Gemmini native-port boundary differences prevent unqualified energy claims. Workload power, inference latency/quality and global optimality are not established. All missing counters/reports remain blank.
'''
 for name,text in [('METHODOLOGY.md',method),('ARCHITECTURAL_MODIFICATIONS.md',arch),('MULTIPLIER_ANALYSIS.md',arch.split('The existing')[0]),('PACKING_ANALYSIS.md',arch+'\nDense external beats carry 8/16/32 weights for W8/W4/W2. Byte-aligned rows add padding only when N*W_BITS is not divisible by eight. Canonical hashes and independent pack/unpack checks prove input identity.\n'),('NUMERICAL_VALIDATION.md',method+'\nSee numerical_validation.csv and raw unit verification logs; each matrix PASS requires zero intended-reference mismatches, successful exit and intact guards.\n'),('LIMITATIONS.md',limits)]:
  (E/name).write_text('# '+name[:-3].replace('_',' ').title()+'\n\n'+text)
 lines=['# Gemmini precision-specialized evaluation','',f'Actual primary results: {len(successes)}/60 PASS; new {validation["new_primary_passed"]}/{len(new)}. Hardware accounted: {len(hardware)}/12. Status: {validation["status"]}.','',method,'',arch,'',limits,'','| Configuration | Active cycles (196 projections) | Invocation cycles | Accepted weight DMA request bytes |','|---|---:|---:|---:|']
 for r in estimates:lines.append(f'| {r["configuration"]} | {r["controller_active"]:,} | {r["invocation"]:,} | {r["weight_DMA_bytes"]} |')
 lines+=['','## Hardware measurements','','| Configuration | Core LUT | Core FF | DSP | BRAM36 / 18 | URAM | Dynamic W | Setup estimate MHz | Timing pass |','|---|---:|---:|---:|---|---:|---:|---:|---|']
 for h in hardware:lines.append('| '+' | '.join(str(x) for x in [h['configuration'],h.get('core_luts',''),h.get('core_ffs',''),h.get('core_dsps',''),str(h.get('core_bram36',''))+'/'+str(h.get('core_bram18','')),h.get('core_uram',''),h.get('dynamic_power_w',''),h.get('setup_derived_estimate_mhz',''),h.get('timing_pass','')])+' |')
 wins=sum(r['cycle_ratio_gemmini_over_lumixed']>1 for r in comparisons);lines+=['',f'Equivalent-precision cycle comparisons: LUMIXED has fewer controller-active cycles in {wins}/{len(comparisons)} matched pairs. All geometries and unfavorable outcomes are retained in gemmini_vs_lumixed.csv. No cross-precision ratio is used as the primary comparison.','', 'Reproduce/resume: `bash run_all.sh start`; report only: `python report.py`. Large raw artifacts are local; checksums are in raw_manifest.json. Sources/patch and configuration recipes are included. Historical W8 evidence commits: 92490c3 and 41f9ca3. No main branch merge or production LUMIXED edit.']
 text='\n'.join(lines)+'\n'
 for name in ['RESULTS.md','FINAL_SUMMARY.md','PUBLICATION_TABLES.md']:(E/name).write_text(text)
 if estimates:
  import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
  plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42});figs=E/'figures';figs.mkdir(exist_ok=True);colors={8:'#577590',4:'#C79A57',2:'#6C9A80'}
  def chart(name,title,rs,val,label):
   good=[r for r in rs if r.get(val) not in [None,'']]
   if not good:return
   fig,ax=plt.subplots(figsize=(11,4.7));ax.bar(range(len(good)),[float(r[val]) for r in good],color=[colors.get(int(r.get('weight_bits',8)),'#577590') for r in good],width=.65);ax.set_xticks(range(len(good)),[r['configuration'] for r in good],rotation=45,ha='right',fontsize=8);ax.set_title(title);ax.set_ylabel(label);ax.grid(axis='y',linewidth=.4,alpha=.3);ax.set_axisbelow(True);fig.tight_layout()
   for ext in ['svg','pdf','png']:fig.savefig(figs/(name+'.'+ext),dpi=220)
   plt.close(fig)
  chart('01_cycles','Gemmini: 196 synthetic projections',estimates,'controller_active','Controller-active cycles')
  chart('02_resources','Core LUTs: post-route utilization',hardware,'core_luts','LUTs')
  chart('03_weight_traffic','Observed weight DMA traffic (W8 unavailable)',estimates,'weight_DMA_bytes','Accepted weight Get request bytes')
  chart('04_equal_precision','Equal-precision cycle ratios',[dict(r,configuration=r['lumixed']+' vs '+r['gemmini']) for r in comparisons],'cycle_ratio_gemmini_over_lumixed','Gemmini / LUMIXED active cycles')
  chart('05_dsps','Core DSPs: specialized arithmetic',hardware,'core_dsps','DSP primitives')
  chart('06_frequency','Post-route setup-derived estimate',hardware,'setup_derived_estimate_mhz','Estimated MHz (not measured Fmax)')
  chart('07_power','Vectorless dynamic power at 50 MHz',hardware,'dynamic_power_w','Estimated W')
  trade=[(g,h) for g in estimates for h in hardware if g['configuration']==h['configuration'] and h.get('core_luts') not in [None,'']]
  if trade:
   fig,ax=plt.subplots(figsize=(7,4.7))
   for g,h in trade:
    ax.scatter(float(h['core_luts']),g['controller_active']/1e6,color=colors[g['weight_bits']],marker='o' if g['DMA_ID']==8 else 's');ax.annotate(g['configuration'],(float(h['core_luts']),g['controller_active']/1e6),fontsize=7,xytext=(3,3),textcoords='offset points')
   ax.set_xlabel('Post-route core LUTs');ax.set_ylabel('196-projection active cycles (million)');ax.set_title('Compatible specialized Gemmini trade-offs');ax.grid(linewidth=.4,alpha=.3);fig.tight_layout()
   for ext in ['svg','pdf','png']:fig.savefig(figs/('08_tradeoffs.'+ext),dpi=220)
   plt.close(fig)

 if package:
  save(E/'raw_manifest.json',{str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in RAW.rglob('*') if p.is_file()})
 return validation
if __name__=='__main__':print(json.dumps(summarize('--package' in sys.argv),indent=2))
