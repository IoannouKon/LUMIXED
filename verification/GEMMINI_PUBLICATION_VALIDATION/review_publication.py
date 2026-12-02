#!/usr/bin/env python3
"""Post-run software audit and publication interpretation; never invokes a simulator."""
import sys
sys.dont_write_bytecode=True
import csv,hashlib,json,pathlib,re,shutil,struct,subprocess
from prepare import ROOT,CY,L,E,RAW,CACHE,sha,save,snapshot

def rows(name):return list(csv.DictReader((E/name).open()))
def audit():
 import run_sweep as reference
 import finalize
 configs=json.loads((E/'configurations.json').read_text());cases=sorted((RAW/'cases').glob('*/*/result.json'));assert len(cases)==20
 checked=[];totals={}
 for file in cases:
  r=json.loads(file.read_text());p=file.parent;assert r['result']=='PASS' and r['simulator_exit']==0 and r['guards']=='PASS'
  assert r['key']['reference_impl_sha256']==sha(E/'run_sweep.py')
  assert r['key']['reference_math_sha256']==sha(L/'software/tests/src/prepare_test_vectors.py')
  assert sha(CACHE/'build'/r['configuration']/'simulator')==r['simulator_sha256']
  for key,f in [('firmware_sha256','test.riscv'),('input_sha256','x.bin'),('weight_row_major_sha256','w.bin'),('output_sha256','output.bin')]:assert r[key]==sha(p/f)
  raw=(p/'simulator.log').read_bytes();assert b'GEMMINI_GUARDS PASS' in raw
  match=re.search(rb'GEMMINI_BINARY (\d+)\n',raw);assert match and int(match[1])==r['R']*r['N']*4
  payload=raw[match.end():match.end()+int(match[1])];assert payload==(p/'output.bin').read_bytes()
  assert raw[match.end()+int(match[1]):].startswith(b'\nGEMMINI_END\n')
  exit_record=json.loads((p/'simulator.exit.json').read_text());assert exit_record==dict(timeout=False,returncode=0)
  cycles=re.search(rb'GEMMINI_CYCLES invocation=(\d+) setup=(\d+) controller_active=(\d+) ld_only=(\d+) st_only=(\d+) ex_only=(\d+) ld_st=(\d+) ld_ex=(\d+) st_ex=(\d+) ld_st_ex=(\d+) execute_active=(\d+)',raw);assert cycles
  keys=['invocation','setup','controller_active','ld_only','st_only','ex_only','ld_st','ld_ex','st_ex','ld_st_ex','execute_active']
  assert all(r[k]==int(v) for k,v in zip(keys,cycles.groups()))
  expected,exact=reference.reference((p/'x.bin').read_bytes(),(p/'w.bin').read_bytes(),r['K'],r['N'],r['array'])
  assert expected==payload and exact==(p/'exact_math_reference.bin').read_bytes()
  m=reference.metrics(payload,exact)
  checked.append(dict(configuration=r['configuration'],projection=r['projection'],elements=r['elements'],reference_recomputed=True,actual_order_tiled_bit_matches=r['elements'],exact_math_bit_matches=m['exact_math_bit_matches'],relative_l2=m['relative_l2'],max_relative_error=m['max_relative_error'],max_ulp_error=m['max_ulp_error'],output_sha256=sha(p/'output.bin')))
  t=totals.setdefault(r['configuration'],dict(controller_active=0,invocation=0,calls=0))
  for k in ['controller_active','invocation']:t[k]+=r['occurrences']*r[k]
  t['calls']+=r['occurrences']
 for r in rows('weighted_196_projection_cycles.csv'):
  assert totals[r['configuration']]=={k:int(r[k]) for k in ['controller_active','invocation','calls']}
 # Recompute comparisons from their authoritative pinned branch CSVs, not only existing ratio columns.
 id8=ROOT/'research/publication-cycle-validation/verification/PUBLICATION_CYCLE_VALIDATION/weighted_projection_cycles.csv'
 id16=ROOT/'research/id16-publication-evaluation/verification/ID16_PUBLICATION_EVALUATION/id16_projection_cycles.csv'
 authoritative={}
 for r in csv.DictReader(id8.open()):authoritative[(f'B{r["B"]}/RF{r["RF"]}/YS{r["YS"]}/ID8',int(r['W']),r['scaling'])]=int(r['total'])
 grouped={}
 for r in csv.DictReader(id16.open()):
  key=(f'B{r["B"]}/RF{r["RF"]}/YS{r["YS"]}/ID16',int(r['W']),r['scaling']);grouped[key]=grouped.get(key,0)+int(r['occurrences'])*int(r['total'])
 authoritative.update(grouped)
 equal=rows('lumixed_vs_gemmini_w8.csv');cross=rows('cross_precision_w4_w2_vs_gemmini_w8.csv')
 for r in equal+cross:
  l=authoritative[(r['lumixed'],int(r['lumixed_weight_bits']),'OFF')];g=totals[r['gemmini']]['controller_active']
  assert l==int(r['lumixed_active_cycles']) and g==int(r['gemmini_active_cycles'])
  assert abs(float(r['active_ratio_gemmini_over_lumixed'])-g/l)<1e-14
 comp=finalize.compatibility(configs)
 assert all(r.get('normalized_reachable_differences')==0 and r.get('reachable_module_count')==134 for r in comp if r['ids']==8)
 assert all(not r['matched_id8_parameters'] for r in comp if r['ids']==16)
 # Fresh read-only closure exports for another separately authorized implementation workspace.
 exports={}
 for c in configs:
  folder=CACHE/'build'/c['configuration'];coll=next(folder.glob('generated-src/*/gen-collateral'));modules={}
  for p in list(coll.glob('*.sv'))+list(coll.glob('*.v')):
   for block in re.finditer(r'(?ms)^\s*module\s+(\w+)\b.*?^\s*endmodule\b[^\n]*',p.read_text(errors='replace')):modules[block[1]]=(p,block[0])
  used=set();todo=['Gemmini']
  while todo:
   name=todo.pop()
   if name in used:continue
   assert name in modules;used.add(name)
   text=re.sub(r'/\*.*?\*/|//[^\n]*','',modules[name][1],flags=re.S)
   todo.extend((set(re.findall(r'\b[A-Za-z_]\w*\b',text)) & set(modules))-used)
  sources=sorted(set(modules[n][0] for n in used));dst=RAW/'rtl_handoff_v2'/c['configuration'];dst.mkdir(parents=True,exist_ok=True)
  hashes={}
  for p in sources:
   target=dst/p.name
   if target.exists():assert sha(target)==sha(p)
   else:shutil.copyfile(p,target);target.chmod(0o444)
   hashes[p.name]=sha(target)
  canonical=json.dumps(hashes,sort_keys=True,separators=(',',':')).encode();closure=hashlib.sha256(canonical).hexdigest()
  manifest=dict(configuration=c,top='Gemmini',clock='clock',reset='reset',reachable_modules=sorted(used),sources_sha256=hashes,closure_sha256=closure,closure_hash_definition='SHA256(JSON source filename->SHA256, sort_keys=True,separators=(comma,colon))',simulator_sha256=sha(folder/'simulator'),generator_sha256=sha(CACHE/'toolchain/publication-generator.jar'),chipyard_revision='c1d7d78e43f8d46fd08f0ad29afcbe26eb1ca2f9',lumixed_frozen_revision='13c701bce0dc2e45fd0dba9877b65ab35b2beae8',gemmini_upstream='8c3f9923a44a2fe2c7930587be297d6d4f8c09ca',qualification='Actual validated elaborated core closure; raw RTL local; no new implementation; immutable source files')
  save(dst/'manifest.json',manifest);exports[c['configuration']]=dict(path=str(dst),closure_sha256=closure,source_files=len(sources),reachable_modules=len(used),manifest_sha256=sha(dst/'manifest.json'))
 save(E/'rtl_handoff_manifest.json',exports)
 orig=snapshot()==json.loads((ROOT/'original-preservation.json').read_text());assert orig
 per=rows('per_projection_lumixed_vs_gemmini.csv')
 review=dict(primary_cases=20,smoke_cases=12,reference_recomputed_outputs=sum(r['elements'] for r in checked),reference_mismatches=0,exact_math_bit_matches=sum(r['exact_math_bit_matches'] for r in checked),unexpected_nonfinite=0,guards_all_pass=True,all_exit_codes_zero=True,weighted_totals_match_raw_counters=True,authoritative_comparison_totals_match=True,equal_precision_weighted_comparisons=len(equal),equal_precision_lumixed_cycle_wins=sum(float(r['active_ratio_gemmini_over_lumixed'])>1 for r in equal),equal_precision_individual_comparisons=len(per),equal_precision_individual_lumixed_cycle_wins=sum(float(r['ratio_gemmini_active_over_lumixed'])>1 for r in per),cross_precision_weighted_comparisons=len(cross),cross_precision_lumixed_cycle_wins=sum(float(r['active_ratio_gemmini_over_lumixed'])>1 for r in cross),ppa_id8_normalized_reachable_modules_match={'4x4':'134/134','8x8':'134/134'},ppa_id16_compatibility='No matched implementation; ID16 historical settings differ',original_checkout_unchanged=orig,no_new_simulation=True,no_vivado=True,numerical_by_case=checked)
 save(E/'publication_review.json',review)
 lines=['## Reviewed publication conclusions','', '**Equal-precision W8:** Gemmini has fewer controller-active cycles in all 12 aggregate comparisons and all 60 individual-GEMM comparisons. LUMIXED does not demonstrate a W8 cycle lead here. Its best aggregate geometry is B8/RF4/YS4; its W8 total is 293,939,296 cycles at ID8 and 294,143,388 at ID16.','', '**Cross-precision only:** LUMIXED W4/W2 has fewer cycles in 17/24 aggregate comparisons against Gemmini W8. All tested points beat the 4×4 Gemmini W8 cycle count. Against 8×8 W8, B8/RF4/YS4 wins with W4 and W2 at both ID counts; B16/RF4/YS2 ID8 also wins with W2. Other tested points lose. These are different quantized weights and arithmetic workloads, not equal-quality W8 accelerator speedups.','', '| LUMIXED B8/RF4/YS4 | Gemmini reference | W8 ratio | W4 ratio* | W2 ratio* |','|---|---|---:|---:|---:|']
 for ids in [8,16]:
  for d in [4,8]:
   rr={int(r['lumixed_weight_bits']):float(r['active_ratio_gemmini_over_lumixed']) for r in equal+cross if r['lumixed']==f'B8/RF4/YS4/ID{ids}' and r['gemmini']==f'gemmini_{d}x{d}_id{ids}'}
   lines.append(f'| ID{ids} | {d}×{d}, ID{ids} | {rr[8]:.3f}× | {rr[4]:.3f}× | {rr[2]:.3f}× |')
 lines+=['','Ratio = Gemmini controller-active / LUMIXED controller-active; above 1 favors LUMIXED cycles. *W4/W2 columns are cross-precision. Firmware boundaries, memory concurrency and dependency qualifications above remain applicable.','', '**DMA sensitivity:** Gemmini ID16 reduces weighted active cycles by 0.00658% on 4×4 and 6.56786% on 8×8. This does not imply the same sensitivity in LUMIXED, which has a shared DMA pool.','', '**Hardware tradeoff:** Archived rounded scaling-OFF LUMIXED ID8 points use zero DSPs versus 169/224 for Gemmini 4×4/8×8. That is a DSP-use advantage, not a universal LUT, BRAM, power or energy advantage. LUMIXED PPA uses a registered context while Gemmini uses a bare OOC core. Do not rank their vectorless power or derive a fair energy winner from those different boundaries.','', '**PPA compatibility:** Both freshly simulated ID8 Gemmini configurations match all 134 reachable archived core RTL modules (including the four SRAM definitions inside the shared memory file) after removing comments/whitespace and the source-root prefix in assertion diagnostics only. This is a strong structural check, not formal equivalence. The ID16 configurations change queue/tracker geometry and have no matching PPA in this family; older ID16 PPA with different acc_read_small_width/has_dw_convs must not be reused.','', '**Timing qualification:** Both archived Gemmini ID8 designs routed, but global hold failed; 4×4 also narrowly missed 50 MHz setup, while 8×8 passed internal setup/hold. The archived setup-based 49.873/50.615 MHz values are not fully verified usable clocks. No physical speedup or energy advantage is established by the cycle comparison.','', '**Independent final audit:** 20/20 payloads, firmware/operand/model hashes, simulator exits, guards, raw counters and weighted totals were rechecked. All 131,072 output words were recomputed against the independent intended tiled FP32 arithmetic with zero mismatches. Mathematical single-round accuracy is separate; cancellation-sensitive ULP/relative-error cases are preserved in numerical_validation.csv and publication_review.json. No additional simulator or Vivado process was launched for this review.','']
 path=E/'RESULTS.md';text=path.read_text();marker='## Reviewed publication conclusions';text=text.split(marker)[0].rstrip()+'\n\n'+'\n'.join(lines);path.write_text(text)
 # Compact build commands and consumed source inventories; no generated executables/JARs.
 out=E/'manifests';out.mkdir(exist_ok=True)
 for c in configs:
  for name in ['complete.json','build.command.json','build.exit.json']:
   p=CACHE/'build'/c['configuration']/name
   if p.exists():shutil.copyfile(p,out/(c['configuration']+'_'+name))
 shutil.copyfile(CACHE/'toolchain/generator_complete.json',out/'generator_complete.json')
 print(json.dumps({k:v for k,v in review.items() if k!='numerical_by_case'},indent=2))
 return review
if __name__=='__main__':audit()
