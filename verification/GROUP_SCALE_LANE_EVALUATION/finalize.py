#!/usr/bin/env python3
"""Complete lane-count analysis and compact reports, without synthesis."""
from pathlib import Path
import os,json,csv,itertools,tarfile,sys,shutil
import common as c
ROOT=c.ROOT;BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
sys.path.append(str(OLD));from metrics import np
STAGES=['load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select','total']
def csvread(p):return list(csv.DictReader(p.open()))
def csvwrite(p,rows):
 with p.open('w') as f:w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def analyze():
 rows=[json.loads(f.read_text()) for f in (ROOT/'raw').glob('GS*/result.json')]
 expected=set(itertools.product([1,2],[8,4,2],['Q','K_V','O','GATE_UP','DOWN']))
 assert len(rows)==30 and {(r['GROUP_SCALE_YS'],r['W'],r['projection']) for r in rows}==expected
 rows.sort(key=lambda r:(r['GROUP_SCALE_YS'],-r['W'],r['projection']))
 refs={f"B8_RF4_YS4_ID8_scaled_W{r['W']}_{r['projection']}":r for r in csvread(ROOT/'baselines/lane4_projection_cycles.csv')}
 checks=json.loads((ROOT/'retirement_comparison.json').read_text());assert len(checks)==30 and all(r['same_per_output_operand_multiset'] for r in checks)
 rtl=json.loads((ROOT/'structural_RTL_comparison.json').read_text())
 assert len(rtl)==3 and all(r['FP32_FMA_instances']==r['GROUP_SCALE_YS'] for r in rtl)
 memory=json.loads((ROOT/'memory_provenance.json').read_text());assert len(memory)==2 and all(r['memory_sources_identical'] for r in memory)
 flat=[];comparison=[];numeric=[]
 for r in rows:
  assert r['simulator_exit']==0 and r['arithmetic_mismatches']==0
  assert c.sha(ROOT/'raw'/r['case']/'output.bin')==r['output_sha256']
  b=refs[r['baseline_case']]
  assert all(r[k]==b[k] for k in ['input_sha256','weights_sha256','scales_sha256','reference_sha256'])
  assert r['firmware_sha256']==b['elf_sha256']
  assert r['total']==sum(r[k] for k in ['load_x','generate_brams','load_w_and_select','store_o'])
  q=next(x for x in checks if x['case']==r['case'])
  assert q['retirement_profiles']['variant']['active_cycles']==r['contribution_batches']
  flat.append({k:v for k,v in r.items() if not isinstance(v,(dict,list))})
  d={k:r[k] for k in ['case','GROUP_SCALE_YS','W','projection','R','K','N','group_size','occurrences']}
  for key in STAGES:d['lane4_'+key]=int(b[key]);d['variant_'+key]=r[key];d['delta_'+key]=r[key]-int(b[key])
  d['cycle_overhead_percent']=100*d['delta_total']/int(b['total'])
  comparison.append(d)
  n=json.loads((ROOT/'raw'/r['case']/'numerical.json').read_text())
  numeric.append(dict(case=r['case'],outputs_identical_to_lane4=r['output_matches_baseline'],arithmetic_mismatches=0,
   **{'exact_'+k:v for k,v in n['versus_exact'].items()},**{'lane4_'+k:v for k,v in n['versus_lane4'].items()}))
 csvwrite(ROOT/'new_projection_cycles.csv',flat);csvwrite(ROOT/'cycle_comparison.csv',comparison);csvwrite(ROOT/'numerical_accuracy.csv',numeric)
 allrows=[]
 for b in refs.values():
  allrows.append(dict(GROUP_SCALE_YS=4,W=int(b['W']),projection=b['projection'],occurrences=int(b['occurrences']),**{k:int(b[k]) for k in STAGES},evidence='reused validated Rocket result'))
 for r in rows:allrows.append(dict(GROUP_SCALE_YS=r['GROUP_SCALE_YS'],W=r['W'],projection=r['projection'],occurrences=r['occurrences'],**{k:r[k] for k in STAGES},evidence='new Rocket simulation'))
 csvwrite(ROOT/'all_lane_projection_cycles.csv',allrows)
 weighted=[]
 for lanes in [4,2,1]:
  for w in [8,4,2]:
   group=[r for r in allrows if r['GROUP_SCALE_YS']==lanes and r['W']==w]
   assert len(group)==5 and sum(r['occurrences'] for r in group)==196
   item=dict(GROUP_SCALE_YS=lanes,W=w,calls=196,logical_MACs=1761607680,**{k:sum(r['occurrences']*r[k] for r in group) for k in STAGES})
   baseline=sum(int(r['total'])*int(r['occurrences']) for r in refs.values() if int(r['W'])==w)
   item['lane4_cycles']=baseline;item['delta_cycles']=item['total']-baseline;item['cycle_overhead_percent']=100*item['delta_cycles']/baseline
   weighted.append(item)
 csvwrite(ROOT/'weighted_196_projection_cycles.csv',weighted)
 keys=['selection_issue_cycles','dma_only_wait','group_credit_only_wait','joint_dma_group_wait','group_drain_cycles','other_tail_cycles','other_blocked_cycles','contribution_batches','contribution_rows']
 profiles=[]
 for lanes in [1,2]:
  for w in [8,4,2]:
   group=[r for r in rows if r['GROUP_SCALE_YS']==lanes and r['W']==w]
   p=dict(GROUP_SCALE_YS=lanes,W=w,**{k:sum(r[k]*r['occurrences'] for r in group) for k in keys})
   p['combined_cycles']=sum(r['combined_cycles']*r['occurrences'] for r in group)
   p['dma_blocked_including_joint']=p['dma_only_wait']+p['joint_dma_group_wait'];p['group_blocked_including_joint']=p['group_credit_only_wait']+p['joint_dma_group_wait']
   p['useful_FMA_rows_per_combined_cycle']=p['contribution_rows']/p['combined_cycles']
   profiles.append(p)
 csvwrite(ROOT/'bottleneck_summary.csv',profiles)
 commands=[]
 for f in sorted((ROOT/'raw').glob('GS*/simulation.command.json')):
  s=f.read_text()
  for a,b in [(str(ROOT),'$LANE_ROOT'),(str(BASE),'$ID8_ROOT'),(str(OLD),'$ACCURACY_ROOT'),(str(c.CY),'$CHIPYARD_ROOT')]:s=s.replace(a,b)
  commands.append(dict(case=f.parent.name,command=json.loads(s)))
 c.save(ROOT/'REPRODUCTION_COMMANDS.json',commands)
 firmware={r['case']:r for r in json.loads((BASE/'firmware_evidence_manifest.json').read_text())}
 c.save(ROOT/'firmware_reference_manifest.json',dict(id8_archive=json.loads((BASE/'raw_archive.json').read_text()),cases=[dict(case=r['case'],original_case=r['baseline_case'],firmware=firmware[r['baseline_case']]['files']['test.riscv'],exact_reference=firmware[r['baseline_case']]['files']['expected.bin'],firmware_recompiled=False) for r in rows]))
 original={r['case']:r for r in json.loads((BASE/'firmware_evidence_manifest.json').read_text())}
 c.save(ROOT/'firmware_reference_manifest.json',dict(id8_archive=json.loads((BASE/'raw_archive.json').read_text()),cases=[dict(case=r['case'],original_case=r['baseline_case'],firmware=original[r['baseline_case']]['files']['test.riscv'],exact_reference=original[r['baseline_case']]['files']['expected.bin'],firmware_recompiled=False) for r in rows]))
 facts=dict(new_cases=30,reused_lane4_cases=15,arithmetic_mismatches=0,operand_multiset_mismatches=0,
  outputs_identical_to_lane4=sum(r['output_matches_baseline'] for r in rows),order_sensitive_outputs_cases=sum(not r['output_matches_baseline'] for r in rows),
  unexpected_nan=sum(r['unexpected_nan'] for r in rows),unexpected_inf=sum(r['unexpected_inf'] for r in rows),production_RTL_modified=False,Vivado_executed=False)
 c.save(ROOT/'validation_summary.json',facts)
 plots(weighted,comparison,profiles);documents(weighted,profiles,facts)
 # Preserve model build commands/logs, not binaries/caches.
 for lanes in [1,2]:
  folder=Path(json.loads((ROOT/f'manifests/GS{lanes}.json').read_text())['folder'])
  dest=ROOT/'raw/provenance'/f'GS{lanes}';dest.mkdir(parents=True,exist_ok=True)
  for name in ['build.log','build.command.json','complete.json','observer.sv']:
   if (folder/name).exists():shutil.copy2(folder/name,dest/name)
 print('Analysis PASS: 30 new cases, 15 reused baselines; all numerical/operand checks passed',flush=True)
def plots(weighted,comparison,profiles):
 os.environ['MPLCONFIGDIR']=str(ROOT/'cache/matplotlib')
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from matplotlib.colors import TwoSlopeNorm
 plt.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
 out=ROOT/'figures';out.mkdir(exist_ok=True)
 def save(fig,name):
  for ext in ['pdf','svg','png']:fig.savefig(out/f'{name}.{ext}',dpi=600,bbox_inches='tight')
  svg=out/f'{name}.svg';svg.write_text(''.join(line.rstrip()+'\n' for line in svg.read_text().splitlines()));plt.close(fig)
 fig,ax=plt.subplots(figsize=(6.8,3.2),constrained_layout=True)
 for i,lanes in enumerate([4,2,1]):
  ax.bar(np.arange(3)+(i-1)*.25,[next(r['total']/1e6 for r in weighted if r['GROUP_SCALE_YS']==lanes and r['W']==w) for w in [8,4,2]],width=.24,label=f'{lanes} scaling/FMA lanes')
 ax.set_xticks(range(3),['W8','W4','W2']);ax.set_ylabel('196-projection cycles (million)');ax.legend(frameon=False);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);save(fig,'weighted_lane_cycles')
 shapes=['Q','K_V','O','GATE_UP','DOWN'];keys=[(n,w) for n in [2,1] for w in [8,4,2]]
 v=np.array([[next(r['cycle_overhead_percent'] for r in comparison if (r['GROUP_SCALE_YS'],r['W'],r['projection'])==(n,w,s)) for s in shapes] for n,w in keys])
 limit=max(1,float(np.max(np.abs(v))));fig,ax=plt.subplots(figsize=(7.2,3.6),constrained_layout=True)
 im=ax.imshow(v,cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-limit,vcenter=0,vmax=limit),aspect='auto')
 ax.set_xticks(range(5),['Query','Key/Value','Attention out','Gate/Up','Down']);ax.set_yticks(range(6),[f'{n} lanes, W{w}' for n,w in keys])
 for i in range(6):
  for j in range(5):ax.text(j,i,f'{v[i,j]:+.2f}',ha='center',va='center',fontsize=8,color='white' if abs(v[i,j])>.55*limit else 'black')
 fig.colorbar(im,ax=ax,label='Cycle overhead vs 4 lanes (%)');save(fig,'projection_overhead')
 fig,ax=plt.subplots(figsize=(7.2,3.2),constrained_layout=True);bottom=np.zeros(6)
 for field,label in [('selection_issue_cycles','Selection issue'),('dma_only_wait','DMA only'),('group_credit_only_wait','Group credits only'),('joint_dma_group_wait','Joint DMA/group'),('group_drain_cycles','Group drain'),('other_tail_cycles','Other tail'),('other_blocked_cycles','Other')]:
  vals=np.array([next(r[field]/r['combined_cycles']*100 for r in profiles if (r['GROUP_SCALE_YS'],r['W'])==key) for key in keys])
  ax.bar(range(6),vals,bottom=bottom,label=label);bottom+=vals
 ax.set_xticks(range(6),[f'{n} lanes\nW{w}' for n,w in keys]);ax.set_ylabel('Combined-state cycles (%)');ax.set_ylim(0,100);ax.legend(frameon=False,fontsize=7,ncol=2,loc='upper left',bbox_to_anchor=(1,1));save(fig,'combined_state_bottlenecks')
def documents(weighted,profiles,facts):
 table=['| Scaling/FMA lanes | W | Weighted cycles | Delta cycles vs 4 | Overhead |','|---:|---|---:|---:|---:|']
 for r in weighted:table.append(f"| {r['GROUP_SCALE_YS']} | W{r['W']} | {r['total']:,} | {r['delta_cycles']:+,} | {r['cycle_overhead_percent']:+.3f}% |")
 (ROOT/'PUBLICATION_TABLES.md').write_text('# Weighted 196-projection comparison\n\n'+'\n'.join(table)+'\n\nR4, B8/RF4/YS4/ID8, FP32 inputs/outputs, deferred FP16 group scales and rounded accumulation. 28Q+56KV+28O+56Gate/Up+28Down =196 calls, 1,761,607,680 logical MACs. Positive overhead means more cycles.\n')
 max1=max(r['cycle_overhead_percent'] for r in weighted if r['GROUP_SCALE_YS']==1);max2=max(r['cycle_overhead_percent'] for r in weighted if r['GROUP_SCALE_YS']==2)
 (ROOT/'REPORT.md').write_text(f"""# Group-scaling lane trade-off

## Scope and measurements

All 30 new Rocket simulations and independent ordered FP32 replay checks completed. All 30 full per-output fragment-operand multisets match the existing four-lane baseline. {facts['outputs_identical_to_lane4']} outputs are byte-identical to baseline; {facts['order_sensitive_outputs_cases']} differ with changed retirement ordering. Unexpected NaN/Inf counts are {facts['unexpected_nan']}/{facts['unexpected_inf']}. All outcomes remain in the data.

Only GROUP_SCALE_YS changes from 4 to 2 or 1. Constructor equality verifies every other parameter. B8/RF4/YS4/ID8, FP32 input/output, rounded accumulation, deferred scaling, R4, maximum K/N3072, 8-byte beats and two weight buffers remain fixed. Original firmware and activation/weight/scale bytes are reused verbatim. Runtime G remains 32 for W8/W4 and 64 for W2. Source/dependencies are frozen to publication revision 37476491457ee409fb7570ccdb93e7064c2d088b and its recorded generator/tool hashes.

All 15 four-lane results are reused; no four-lane simulations were repeated. PUBLICATION_TABLES.md gives the nine weighted comparisons. Maximum measured weighted overhead across precisions is {max2:+.3f}% for two lanes and {max1:+.3f}% for one lane. Per-projection/stage deltas retain both gains and regressions.

## Why sharing adds or hides cycles

The existing shared engine processes a four-row fragment in two batches with two lanes or four batches with one lane. Initialization clears all rows without using FMA lanes. The last batch can accept the next fragment and overlap synchronous scale lookup. Per-bank fragment FIFOs and their reserved credits are unchanged. Lower service rate can fill these queues, deassert canIssue, and backpressure the selection pipeline.

Some service cycles overlap DMA work. A final fragment and its output-memory update must drain before the K window changes, so not every extra scaling cycle can be hidden. The observer separately records selection issues, DMA-only stalls, group-credit-only stalls, simultaneous DMA/group blocking, group drain, other tail and other blocking. These mutually exclusive categories must sum exactly to the original combined-state counter. Observer state counts also match load/generation/combined/store counters in every run. DMA reservation statistics are scoped to the combined state.

A low canIssue signal while no input is needed is not labelled a causal credit stall. Engine-nonempty cycles may overlap useful work; they are not added to total. Bottleneck summaries retain joint blocking instead of double-counting it as two independent delays. Group drain specifically counts the completed-input tail while the engine or tagged write is pending.

Raw retirement timestamps independently quantify contribution rows, active retirement cycles, maximum rows committed per cycle and retirement span. They verify the batching service rate without treating activity as a physical power measurement. Direct bottleneck signals were not recorded for most four-lane archived runs; baseline-specific missing profiles are not fabricated.

## Arithmetic and numerical sensitivity

Independent host replay matches every observed FP32 FMA update and final output bit pattern. Separately, complete fragment-product multisets are compared for all 30 cases and one initialization per output is required. Initialization delta is verified zero; its scale sideband is ignored only because hardware explicitly bypasses FMA on that descriptor, including special-valued unused sidebands. Raw records are retained.

Queue/arbitration timing can permute fragments. FP32 FMA accumulation is non-associative, so identical mathematical fragment sums do not guarantee identical rounded outputs. numerical_accuracy.csv reports deviations from both the four-lane result and the exact reference. The exact bytes reuse Python mathematical references previously corroborated by archived exact RTL; no new exact campaign is run. These projection results do not replace the earlier numerical stress study or erase its 280 NaNs and cancellation failures.

## Structural resource potential

Generated RTL inspection verifies FP32 FMA instance counts 4, 2 and 1, alongside the actual converter instances. This is a structural 50%/75% reduction in FMA instance count, not measured LUT, DSP, power or area savings. Four output rows and their SRAM storage remain. Shared row selection, wider input multiplexing, batch control and forwarding logic also cost resources and can alter timing.

No production RTL was edited. This investigation exercises an existing generation-time option. No synthesis, placement, routing or Vivado installation/execution occurred.

## Recommendation

Evaluate the two-lane design first as the intermediate hardware candidate, retaining four lanes as the performance baseline. Use the measured per-precision overheads rather than a single pooled average: a memory-bound deployment may tolerate more sharing than a retirement-bound workload. One lane is a resource-constrained candidate only if its measured cycle cost is acceptable for the intended workload.

Whether either is worthwhile remains a hardware question. Compare all three under the same device, constraints, registered context, source revision and retention checks. Require measured resource/timing/power evidence before claiming area efficiency or energy improvement. These Rocket cycles use the original mm_magic_t functional memory without +dramsim; they are synthetic Qwen-shaped projections, not full inference, calibrated DDR results or verified FPGA frequency/throughput.
""")
 (ROOT/'README.md').write_text("""# LUMIXED group-scaling lane evaluation

Read REPORT.md and PUBLICATION_TABLES.md. All 30 new cases are validated against the 15 reused GROUP_SCALE_YS=4 Rocket results.

- all_lane_projection_cycles.csv: 45 baseline/variant projection records.
- cycle_comparison.csv: 30 per-projection stage deltas and overheads.
- weighted_196_projection_cycles.csv: nine precision/lane comparisons.
- new_projection_cycles.csv / bottleneck_summary.csv: measured variant counters and exclusive stall categories.
- numerical_accuracy.csv / retirement_comparison.json: exact-reference/4-lane errors and all operand/order checks.
- structural_RTL_comparison.json: actual arithmetic instance counts and archived RTL hashes.
- configurations/, configuration_manifest.json, source_provenance.json, memory_provenance.json: frozen provenance.
- figures/: publication PDF/SVG/PNG.
- REPRODUCTION_COMMANDS.json / firmware_reference_manifest.json / raw checksums/index: reproduction and separate local evidence.

## Detached, resumable reproduction

Restore the original Chipyard/toolchain and numerical/ID8 evidence. Export CHIPYARD_ROOT, ACCURACY_ROOT and ID8_ROOT. Use the recorded conda Python and frozen generator hashes. Compiled simulators, tools and raw archives are intentionally outside Git.

~~~bash
python sweep.py --detach
~~~

The detached coordinator redirects output to cache/sweep.log and per-lane worker logs. A process lock prevents duplicate runs. It skips completed valid cases, preserves incomplete/invalid attempts, and automatically performs structural inspection, arithmetic/order analysis, reporting, raw archiving and publication review. cache/completion.json signals READY or FAILED. No progress polling is needed. Rerun the same command to resume; successful simulations are not repeated. The coordinator never pushes or merges automatically.

The original firmware is referenced by hash/member in the preserved ID8 raw archive. The new archive contains logs, outputs, retirement records, profiles, RTL and build evidence, excluding simulator binaries/caches. Exact reproduction requires those external data/dependency archives or their recorded source rebuilds.

The only hardware constructor change is GROUP_SCALE_YS. Passive simulation observers do not drive DUT signals. Cycle total is load_x + generate_brams + load_w_and_select + store_o; load-W and selection overlap. load_x includes scale preload. Positive overhead is slower. There are no measured hardware savings in this study.
""")
 (ROOT/'VIVADO_NEXT_STEPS.md').write_text("""# Subsequent hardware evaluation — not executed

Vivado is unavailable and was neither installed nor launched.

Compare GROUP_SCALE_YS=1,2,4 with identical B8/RF4/YS4/ID8, FP32 input/output, rounded accumulation and deferred scaling. Use the audited configurations and archived actual standalone RTL under raw/rtl. Keep all other options, dimensions and source/dependency versions fixed.

Reuse the exact registered context and OOC/link/retention procedure from Hardware_Estimation/Rounded_Scaled_ID8_Sweep/reports.tar.gz for B8_RF4_YS4_ID8_ON_ROUNDED_FMA. The source-ID width remains three bits and the context needs no ID-width adaptation. Use xcu250-figd2104-2-e, a 20-ns target clock and the same constraints, synthesis options and resource boundary. Use new output/job directories and preserve all previous results.

Report LUT, FF, DSP, BRAM/URAM, retained hierarchy, critical-path endpoints, WNS/hold, logic/routing delay and comparable power estimates. Include both core and wrapper/context overhead. A reduction in FMA instance count does not establish proportional mapped resource or power reduction; shared multiplexers/control and possible frequency loss must be measured. Cycle-only results do not establish energy or FPGA throughput.
""")
 (ROOT/'FIGURE_CAPTIONS.md').write_text("""# Figure captions

1. Weighted cycles: 196 projection calls, R4, per precision and lane count; lower is fewer controller-active cycles.
2. Projection overhead: percentage relative to the archived four-lane result; positive/red is slower, negative/blue is faster. Labels are rounded for display; CSV retains precision.
3. Exclusive combined-state partition: directly observed one/two-lane runs. Joint DMA/group blocking is a separate category, not counted twice. Group-drain tails are distinguished from other pipeline tails. These profiles are not electrical activity/power measurements.
""")
def archive(target):
 records=[dict(path=str(f.relative_to(ROOT)),bytes=f.stat().st_size,sha256=c.sha(f)) for f in sorted((ROOT/'raw').rglob('*')) if f.is_file() and f.suffix not in {'.o','.jar','.a','.so','.pyc'}]
 if target.exists():
  prior=json.loads((ROOT/'raw_archive.json').read_text());assert c.sha(target)==prior['sha256']
  assert csvread(ROOT/'raw_evidence_index.csv')==[{k:str(v) for k,v in r.items()} for r in records],'Raw evidence changed; use a new archive filename'
  return
 target.parent.mkdir(parents=True,exist_ok=True)
 with tarfile.open(target,'w:gz',compresslevel=1) as tar:
  for r in records:tar.add(ROOT/r['path'],arcname=r['path'],recursive=False)
 csvwrite(ROOT/'raw_evidence_index.csv',records);digest=c.sha(target)
 (ROOT/'raw_evidence.sha256').write_text(digest+'  '+target.name+'\n')
 c.save(ROOT/'raw_archive.json',dict(filename=target.name,bytes=target.stat().st_size,sha256=digest,members=len(records),stored_separately=True,firmware_references_existing_id8_archive=True))
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path);args=p.parse_args();analyze()
 if args.archive:archive(args.archive)
