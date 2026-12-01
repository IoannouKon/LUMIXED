#!/usr/bin/env python3
"""Finalize complete ID16 evidence; never launch simulations or synthesis."""
from pathlib import Path
import os,json,csv,itertools,tarfile,sys
import common as c
ROOT=c.ROOT;BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
sys.path.append(str(OLD));from metrics import np
STAGES=['load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select','total']
def writecsv(path,rows):
 with path.open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def readcsv(path):return list(csv.DictReader(path.open()))
def finish():
 deps=json.loads((ROOT/'dependency_comparison.json').read_text())
 assert deps['frozen_generator_identical'] and deps['tapeout_identical'] and deps['scala_compiler_jars_identical']
 assert all(v.get('same_as_id8',True) for v in deps['tools'].values())
 ppa=json.loads((ROOT/'ppa/readiness.json').read_text())
 assert len(ppa)==4 and all(r['lint_pass'] and not r['Vivado_executed'] for r in ppa)
 runtime=json.loads((ROOT/'memory_runtime_section_comparison.json').read_text())
 assert len(runtime)==12 and all(r['all_instruction_sections_identical'] and not r['unexplained_sections'] for r in runtime)
 sources=json.loads((ROOT/'source_provenance.json').read_text())['production_source_hashes']
 assert all(c.sha(ROOT.parents[1]/'src/main/scala'/k)==v for k,v in sources.items())
 rows=[json.loads(p.read_text()) for p in (ROOT/'raw').glob('B*/result.json')]
 expected=set(itertools.product([(8,4,4),(8,8,2)],['OFF','ON'],[8,4,2],['Q','K_V','O','GATE_UP','DOWN']))
 got={((r['B'],r['RF'],r['YS']),r['scaling'],r['W'],r['case'].split(f"_W{r['W']}_")[1]) for r in rows}
 assert len(rows)==60 and got==expected,f'Incomplete matrix {len(rows)}/60'
 rows.sort(key=lambda r:(r['B'],r['RF'],r['YS'],r['scaling'],-r['W'],r['case']))
 baselines={}
 for r in readcsv(ROOT/'baselines/rounded_publication_cycles.csv'):
  key=f"B{r['B']}_RF{r['RF']}_YS{r['YS']}_ID8_{'scaled' if r['scaling']=='ON' else 'unscaled'}_W{r['W']}_{r['projection']}"
  baselines[key]=r
 comparisons=[];numeric=[]
 for r in rows:
  assert r['simulator_exit']==0 and r['arithmetic_mismatches']==0
  assert c.sha(ROOT/'raw'/r['case']/'output.bin')==r['output_sha256']
  assert r['total']==sum(r[k] for k in ['load_x','generate_brams','load_w_and_select','store_o'])
  b=baselines[r['baseline_case']]
  assert all(r[k]==b[k] for k in ['input_sha256','weights_sha256','reference_sha256'])
  assert r['firmware_sha256']==b['elf_sha256']
  row={k:r[k] for k in ['case','B','RF','YS','W','scaling','group_size','R','K','N','occurrences']}
  for key in STAGES:
   row['id8_'+key]=int(b[key]);row['id16_'+key]=r[key];row['delta_'+key]=r[key]-int(b[key])
  row.update(speedup=int(b['total'])/r['total'],cycle_reduction_percent=100*(int(b['total'])-r['total'])/int(b['total']),
   id16_dma_wait_cycles=r['dma_weight_buffer_wait_cycles'],id8_dma_wait_cycles=None,id8_dma_wait_provenance='not directly recorded',
   id16_peak_reserved_ids=r['peak_reserved_ids'],id16_peak_unreturned=r['peak_unreturned_requests'],id16_reserved_above8_cycles=r['reserved_ids_above8_cycles'])
  if r['baseline_case']=='B8_RF4_YS4_ID8_unscaled_W8_Q':
   row['id8_dma_wait_cycles']=json.loads((BASE/'rocket_timing_trace_analysis.json').read_text())['summary']['rounded']['4']['category_wait_buffer']
   row['id8_dma_wait_provenance']='archived read-only full-Q controller trace'
  comparisons.append(row)
  n=json.loads((ROOT/'raw'/r['case']/'numerical.json').read_text())
  numeric.append(dict(case=r['case'],output_matches_id8=r['output_matches_id8'],arithmetic_mismatches=0,**{'exact_'+k:v for k,v in n['versus_exact'].items()},**{'id8_'+k:v for k,v in n['versus_id8'].items()}))
 writecsv(ROOT/'id16_projection_cycles.csv',[{k:v for k,v in r.items() if not isinstance(v,(list,dict))} for r in rows])
 writecsv(ROOT/'id8_vs_id16_projection_cycles.csv',comparisons);writecsv(ROOT/'numerical_accuracy.csv',numeric)
 weighted=[]
 for key in sorted({tuple(r[k] for k in ['B','RF','YS','W','scaling']) for r in comparisons}):
  group=[r for r in comparisons if tuple(r[k] for k in ['B','RF','YS','W','scaling'])==key]
  assert len(group)==5 and sum(r['occurrences'] for r in group)==196
  item=dict(zip(['B','RF','YS','W','scaling'],key),calls=196,logical_MACs=1761607680)
  for prefix in ['id8','id16','delta']:
   for stage in STAGES:item[prefix+'_'+stage]=sum(r['occurrences']*r[prefix+'_'+stage] for r in group)
  item['speedup']=item['id8_total']/item['id16_total']
  item['cycle_reduction_percent']=100*(item['id8_total']-item['id16_total'])/item['id8_total']
  item['id16_dma_wait_cycles']=sum(r['occurrences']*r['id16_dma_wait_cycles'] for r in group)
  weighted.append(item)
 assert len(weighted)==12
 writecsv(ROOT/'weighted_196_projection_cycles.csv',weighted)
 changes=json.loads((ROOT/'retirement_order_comparison.json').read_text())
 assert {r['case'] for r in changes}=={r['case'] for r in rows if not r['output_matches_id8']}
 assert all(r['same_per_output_operand_multiset'] for r in changes),'Unexplained changed operands'
 c.save(ROOT/'validation_summary.json',dict(cases=60,arithmetic_mismatches=0,outputs_identical_to_id8=sum(r['output_matches_id8'] for r in rows),
  retirement_order_sensitive_cases=len(changes),unexpected_nan=sum(r['unexpected_nan'] for r in rows),unexpected_inf=sum(r['unexpected_inf'] for r in rows),
  projection_improvements=sum(r['delta_total']<0 for r in comparisons),projection_regressions=sum(r['delta_total']>0 for r in comparisons),
  projection_equal=sum(r['delta_total']==0 for r in comparisons),weighted_improvements=sum(r['delta_total']<0 for r in weighted),
  Vivado_executed=False,production_RTL_modified=False))
 commands=[]
 for f in sorted((ROOT/'raw').glob('B*/simulation.command.json')):
  text=f.read_text()
  for a,b in [(str(ROOT),'$ID16_ROOT'),(str(BASE),'$ID8_ROOT'),(str(OLD),'$ACCURACY_ROOT'),(str(c.CY),'$CHIPYARD_ROOT')]:text=text.replace(a,b)
  commands.append(dict(case=f.parent.name,command=json.loads(text)))
 c.save(ROOT/'REPRODUCTION_COMMANDS.json',commands)
 manifest=[];preserved={r['case']:r for r in json.loads((BASE/'firmware_evidence_manifest.json').read_text())}
 for r in rows:
  previous=preserved[r['baseline_case']]
  assert previous['files']['test.riscv']['sha256']==r['firmware_sha256']
  manifest.append(dict(case=r['case'],firmware_recompiled=False,firmware=previous['files']['test.riscv'],exact_reference=previous['files']['expected.bin'],source_id8_raw_archive=json.loads((BASE/'raw_archive.json').read_text())))
 c.save(ROOT/'firmware_reference_manifest.json',manifest)
 plots(comparisons,weighted,rows);documents(comparisons,weighted,rows,changes)
 print('ID16 FINAL VALIDATION PASS: 60 cases; zero observed-arithmetic mismatches',flush=True)
def plots(comparisons,weighted,rows):
 os.environ['MPLCONFIGDIR']=str(ROOT/'cache/matplotlib')
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from matplotlib.colors import TwoSlopeNorm
 plt.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
 out=ROOT/'figures';out.mkdir(exist_ok=True)
 def save(fig,name):
  for ext in ['pdf','svg','png']:fig.savefig(out/f'{name}.{ext}',dpi=600,bbox_inches='tight')
  svg=out/f'{name}.svg';svg.write_text(''.join(line.rstrip()+'\n' for line in svg.read_text().splitlines()));plt.close(fig)
 fig,axes=plt.subplots(2,2,figsize=(7.2,5.0),sharey=True,constrained_layout=True)
 for ax,(rf,ys,mode) in zip(axes.flat,[(4,4,'OFF'),(4,4,'ON'),(8,2,'OFF'),(8,2,'ON')]):
  group=[r for r in weighted if (r['RF'],r['YS'],r['scaling'])==(rf,ys,mode)]
  for offset,prefix,label,color in [(-.18,'id8','ID8','#0072B2'),(.18,'id16','ID16','#D55E00')]:
   vals=[next(r[prefix+'_total'] for r in group if r['W']==w)/1e6 for w in [8,4,2]]
   ax.bar(np.arange(3)+offset,vals,width=.35,label=label,color=color)
  ax.set_xticks(range(3),['W8','W4','W2']);ax.set_title(f'B8/RF{rf}/YS{ys}; scaling {mode}');ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
 axes[0,0].set_ylabel('196-projection cycles (million)');axes[1,0].set_ylabel('196-projection cycles (million)');axes[0,1].legend(frameon=False);save(fig,'weighted_id8_vs_id16')
 keys=sorted({(r['RF'],r['YS'],r['scaling'],r['W']) for r in comparisons});shapes=['Q','K_V','O','GATE_UP','DOWN']
 values=np.array([[next(r['cycle_reduction_percent'] for r in comparisons if (r['RF'],r['YS'],r['scaling'],r['W'],r['case'].split(f"_W{r['W']}_")[1])==(*key,shape)) for shape in shapes] for key in keys])
 limit=max(1,float(np.max(np.abs(values))))
 fig,ax=plt.subplots(figsize=(7.2,5.1),constrained_layout=True);im=ax.imshow(values,cmap='RdBu',norm=TwoSlopeNorm(vmin=-limit,vcenter=0,vmax=limit),aspect='auto')
 ax.set_xticks(range(5),['Query','Key/Value','Attention out','Gate/Up','Down']);ax.set_yticks(range(len(keys)),[f'8/{rf}/{ys}, {mode}, W{w}' for rf,ys,mode,w in keys])
 for i in range(len(keys)):
  for j in range(5):ax.text(j,i,f'{values[i,j]:+.1f}',ha='center',va='center',fontsize=8,color='white' if abs(values[i,j])>limit*.55 else 'black')
 fig.colorbar(im,ax=ax,label='Cycle reduction (%) — positive favours ID16');save(fig,'projection_cycle_reduction')
 fig,axes=plt.subplots(1,2,figsize=(7.2,2.8),sharey=True,constrained_layout=True)
 for ax,(rf,ys) in zip(axes,[(4,4),(8,2)]):
  for mode,style in [('OFF','-'),('ON','--')]:
   group=[r for r in rows if r['RF']==rf and r['scaling']==mode]
   hist=np.sum([np.array(r['reserved_id_histogram'],dtype='f8')*r['occurrences'] for r in group],axis=0);hist=100*hist/hist.sum();ax.plot(range(17),hist,style,label=mode)
  ax.axvline(8,color='grey',lw=.8);ax.set_title(f'B8/RF{rf}/YS{ys}');ax.set_xlabel('Reserved DMA IDs');ax.set_xticks([0,4,8,12,16]);ax.grid(alpha=.2)
 axes[0].set_ylabel('Weighted observed cycles (%)');axes[1].legend(title='Scaling',frameon=False);save(fig,'dma_id_occupancy')
def documents(comparisons,weighted,rows,changes):
 table=['| B/RF/YS | Scaling | W | ID8 cycles | ID16 cycles | Reduction |','|---|---|---|---:|---:|---:|']
 for r in weighted:table.append(f"| {r['B']}/{r['RF']}/{r['YS']} | {r['scaling']} | W{r['W']} | {r['id8_total']:,} | {r['id16_total']:,} | {r['cycle_reduction_percent']:+.3f}% |")
 (ROOT/'PUBLICATION_TABLES.md').write_text('# Weighted 196-projection comparison\n\n'+'\n'.join(table)+'\n\nR4; 28 Query + 56 Key/Value + 28 attention-output + 56 Gate/Up + 28 Down calls. 1,761,607,680 logical MACs. Controller-active cycles, not end-to-end inference time.\n')
 improvements=sum(r['delta_total']<0 for r in comparisons);regressions=sum(r['delta_total']>0 for r in comparisons)
 best=max(comparisons,key=lambda r:r['cycle_reduction_percent']);worst=min(comparisons,key=lambda r:r['cycle_reduction_percent'])
 report=f"""# ID16 publication evaluation

## Measured result

All 60 ID16 Rocket cases completed with zero observed-arithmetic replay mismatches. Against frozen ID8 results, {improvements} projections improve, {regressions} regress and {60-improvements-regressions} are identical. These classifications compare integer cycle totals; no post-hoc numerical or performance tolerance is applied.

Largest cycle reduction: {best['case']}, {best['cycle_reduction_percent']:+.3f}%.
Largest regression: {worst['case']}, {worst['cycle_reduction_percent']:+.3f}%.
PUBLICATION_TABLES.md gives all 12 weighted results; id8_vs_id16_projection_cycles.csv includes every stage of every projection.

## Method and isolation

Source is frozen at 37476491457ee409fb7570ccdb93e7064c2d088b. Four Scala overrides change only Dma_Ids from 8 to 16. Constructor equality is independently checked. FP32 activation/output, rounded accumulation, full-YS deferred scaling or OFF, R4, maximum K/N3072, 8-byte beats and two weight buffers remain unchanged. W8/W4/W2 use the original ID8 operands, scales, group sizes and ELF binaries. No firmware is recompiled. Scaled group sizes remain G32 for W8/W4 and G64 for W2; unscaled G is zero.

Memory remains mm_magic_t in the original Rocket test harness, with +loadmem and without +dramsim. Total equals load_x + generate_brams + load_w_and_select + store_o. Load-W and selection overlap; never add them independently. This memory model is not calibrated board DDR.

Unavoidable differences are DMA-derived storage/source widths and interconnect elaboration, configuration/model names, build paths and passive DMA instrumentation. No production RTL was edited. Source, classpath, compiler, runtime and model provenance are included. Seven common runtime objects match byte-for-byte; the three memory objects differ only in embedded generated-source path strings. All their instruction sections are identical and every allocated code/data section matches after normalizing those known paths (12 object comparisons across four builds).

## DMA observations

The observer samples the actual accelerator clock. Its state counts must match the hardware counters. The combined state is partitioned into issue, weight-buffer waiting, tail and other blocking. dma_weight_buffer_wait_cycles counts READ_ON, column<N and selected buffer not ready in the combined state. Other blocking can include group-engine readiness.

load_w measures DMA activity, not pure waiting. ID8 pure waiting was not recorded for most cases; unavailable cells are explicitly blank. One directly measured ID8 full-Q trace is reused. ID16 waiting and occupancy are directly observed in all 60 cases.

Reserved IDs include returned responses buffered for ordered delivery. peak_unreturned_requests subtracts buffered responses; reserved occupancy alone is not network concurrency. Auxiliary occupancy samples include initialization/drain states as well as counter-active states; state_cycles preserves that boundary. Main totals retain the original PC boundary.

Additional capacity does not guarantee improvement. Examine matched total/stage deltas together with >8 occupancy, full-ID, request-backpressure and response-buffer measurements. A case rarely using more than eight IDs has limited exposure to extra capacity. Using more IDs while regressing demonstrates coupled request/response timing, ordered retirement, prefetch buffering and interconnect scheduling. These profiles localize stalls but do not identify a unique internal arbiter as the cause.

## Numerical validity

{sum(r['output_matches_id8'] for r in rows)}/60 outputs are byte-identical to ID8; {len(changes)} differ. For each changed case, complete per-output fragment-operand multisets are compared after verifying/normalizing only zero-delta finite-scale initialization sidebands. Independent ordered FP32 ADD/FMA replay must match every RTL update and final output bit pattern. Same fragments retiring in different orders can give different rounded results; ordered arithmetic correctness is distinct from equality to exact accumulation.

Exact mathematical reference bytes reuse original Python references corroborated by archived exact RTL outputs. No new exact campaign is run. numerical_accuracy.csv reports deviation against both exact and ID8 rounded outputs. All unfavorable results are retained. The earlier 280 stress NaNs and cancellation failures remain part of the separate accuracy archive.

## Vivado status and limits

Four ID16 standalone cores and registered contexts are prepared; Vivado was not launched. Manifests specify xcu250-figd2104-2-e, 20ns, matched context logic, and necessary four-bit source-ID/16-bit in-flight tracking. No ID16 LUT/DSP/power/timing measurements are claimed. Cycle reductions do not establish FPGA throughput or energy gains until matching ID16 PPA exists.

These are synthetic Qwen-shaped projections, not full inference or equal-quality model benchmarks. Historical cross-build exact-versus-rounded speedups remain invalid causal comparisons; this study changes DMA capacity while preserving firmware and the frozen rounded implementation.
"""

 profile=[]
 for r in weighted:
  group=[x for x in rows if (x['B'],x['RF'],x['YS'],x['W'],x['scaling'])==(r['B'],r['RF'],r['YS'],r['W'],r['scaling'])]
  total=r['id16_total']
  profile.append(dict(B=r['B'],RF=r['RF'],YS=r['YS'],W=r['W'],scaling=r['scaling'],weighted_total=total,
   weighted_dma_weight_wait=r['id16_dma_wait_cycles'],weight_wait_percent=100*r['id16_dma_wait_cycles']/total,
   weighted_generation=r['id16_generate_brams'],weighted_combined=r['id16_load_w_and_select'],
   weighted_output_storage=r['id16_store_o'],reserved_above8=sum(x['occurrences']*x['reserved_ids_above8_cycles'] for x in group),
   selection_issue_cycles=sum(x['occurrences']*x['selection_issue_cycles'] for x in group),
   other_selection_blocked=sum(x['occurrences']*x['other_selection_blocked_cycles'] for x in group)))
 writecsv(ROOT/'bottleneck_summary.csv',profile)
 def value(rf,w,mode,key):
  return next(r[key] for r in weighted if (r['RF'],r['W'],r['scaling'])==(rf,w,mode))
 conclusions=f"""## Where ID16 helps and where it does not

B8/RF4/YS4 W4 improves weighted cycles by {value(4,4,'OFF','cycle_reduction_percent'):.3f}% without scaling and {value(4,4,'ON','cycle_reduction_percent'):.3f}% with scaling. The combined load/select stage falls by {-value(4,4,'OFF','delta_load_w_and_select'):,} and {-value(4,4,'ON','delta_load_w_and_select'):,} cycles respectively. Its W8 results change little: {value(4,8,'OFF','cycle_reduction_percent'):+.3f}% and {value(4,8,'ON','cycle_reduction_percent'):+.3f}%.

B8/RF8/YS2 W8 regresses: weighted cycle reductions are {value(8,8,'OFF','cycle_reduction_percent'):+.3f}% and {value(8,8,'ON','cycle_reduction_percent'):+.3f}%. Combined-stage time increases by {value(8,8,'OFF','delta_load_w_and_select'):,} and {value(8,8,'ON','delta_load_w_and_select'):,} cycles. These unfavorable results are retained. The geometry also shows mixed W4 per-projection effects, with weighted reductions {value(8,4,'OFF','cycle_reduction_percent'):+.3f}% / {value(8,4,'ON','cycle_reduction_percent'):+.3f}%.

All ID16 W2 cases have zero weight-buffer waiting. Their generation and combined-stage counts match ID8; modest total improvements arise from activation/scale preload and output storage. Generation counts match ID8 throughout the entire sweep. load_x includes the initial group-scale preload when scaling is ON.

The reservation profiles show whether the larger capacity is exercised, but do not prove an intrinsic bandwidth gain. Keep the mixed outcomes and the Rocket memory context explicit in the paper. New ID16 PPA and an appropriate target-memory evaluation are still required before selecting ID16 as a physical design improvement.

"""
 assert all(r['dma_weight_buffer_wait_cycles']==0 for r in rows if r['W']==2)
 assert all(r['delta_generate_brams']==0 for r in comparisons)
 assert all(r['delta_load_w_and_select']==0 for r in comparisons if r['W']==2)
 report=report.replace('## Numerical validity',conclusions+'## Numerical validity')
 (ROOT/'FIGURE_CAPTIONS.md').write_text("""# Figure captions

1. **Weighted ID8 versus ID16 cycles.** Same firmware and operands, R4, each precision/mode evaluated over 196 weighted projection calls. Shared vertical scale; lower bars indicate fewer controller-active cycles. No frequency or energy improvement is implied.
2. **Per-projection cycle reduction.** Percent reduction relative to ID8. Positive values favour ID16; negative values preserve regressions. Every one of the 60 projections is shown.
3. **ID16 reservation occupancy.** Per-geometry distributions, separately for scaling OFF/ON, pooling W8/W4/W2 with 196 weighted calls per precision. Reservations include buffered returned responses and all observed nonidle states, including initialization/drain. The vertical line marks the old capacity of eight; this plot is not a network-inflight histogram or a particular model's precision mixture.
""")

 (ROOT/'REPORT.md').write_text(report)
 (ROOT/'README.md').write_text("""# LUMIXED ID16 publication evaluation

Start with REPORT.md and PUBLICATION_TABLES.md. All 60 Rocket simulations and independent ordered-arithmetic checks are complete. Production RTL and previous evidence are unchanged.

- id16_projection_cycles.csv: every counter, pure weight-buffer wait and DMA profile.
- id8_vs_id16_projection_cycles.csv: matched stage deltas, speedups and reductions.
- weighted_196_projection_cycles.csv: 12 five-shape/196-call comparisons.
- numerical_accuracy.csv / retirement_order_comparison.json: errors and changed-order checks.
- configurations/, configuration_manifest.json, source_provenance.json, dependency_comparison.json: frozen provenance.
- baselines/: reused ID8 data.
- figures/: publication PDF/SVG/PNG.
- ppa/: subsequent Vivado inputs and RTL hashes; no Vivado execution.
- firmware_reference_manifest.json: unchanged ELF/reference members in the ID8 local archive.
- REPRODUCTION_COMMANDS.json and raw index/checksums: actual commands and local evidence.

## Reproduction

Restore the recorded Chipyard/toolchain workspace and original numerical/ID8 evidence. Export CHIPYARD_ROOT, ACCURACY_ROOT and ID8_ROOT. Use the recorded conda Python and frozen dependency hashes. The compact checkout excludes compiled simulators, toolchains and raw archives; obtaining those separately or rebuilding exact dependencies is required.

~~~bash
python prepare_configuration.py
python launch.py
python inspect_builds.py
python compare_runtime_objects.py
python compare_retirements.py
python prepare_vivado.py
python finalize_id16.py --archive /path/outside/repository/id16-publication-raw-evidence.tar.gz
~~~

Workers own disjoint geometries. Completed cases are reused on restart; preserve any failed attempt before retrying. Finalization rejects missing cases, altered inputs/firmware, arithmetic mismatches or unexplained fragment differences. Use a fresh run directory; never overwrite archives.

DMA capacity is the sole hardware constructor change. The API has no runtime DMA-ID cap, so ID8 firmware is reused verbatim. Read-only observers do not drive DUT signals. REPORT.md defines counter/occupancy boundaries and missing ID8 pure-wait evidence.
""")
def archive(target):
 assert not target.exists(),'Refusing to overwrite an existing archive'
 target.parent.mkdir(parents=True,exist_ok=True);records=[]
 with tarfile.open(target,'w:gz',compresslevel=1) as tar:
  for f in sorted((ROOT/'raw').rglob('*')):
   if not f.is_file() or f.suffix in {'.o','.jar','.a','.so','.pyc'}:continue
   rel=str(f.relative_to(ROOT));records.append(dict(path=rel,bytes=f.stat().st_size,sha256=c.sha(f)));tar.add(f,arcname=rel,recursive=False)
 writecsv(ROOT/'raw_evidence_index.csv',records)
 digest=c.sha(target);(ROOT/'raw_evidence.sha256').write_text(digest+'  '+target.name+'\n')
 c.save(ROOT/'raw_archive.json',dict(filename=target.name,bytes=target.stat().st_size,sha256=digest,members=len(records),stored_separately=True,firmware_references_existing_id8_archive=True))
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path);args=p.parse_args();finish()
 if args.archive:archive(args.archive)
