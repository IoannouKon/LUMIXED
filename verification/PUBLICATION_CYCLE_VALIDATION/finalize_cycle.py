#!/usr/bin/env python3
"""Finalize only after the complete Rocket matrix validates; never launch RTL tools."""
import argparse,csv,json,hashlib,gzip,tarfile,os,shutil,itertools,subprocess,re,sys
from pathlib import Path
import common as c
OLD=Path(os.environ["ACCURACY_ROOT"]);sys.path.append(str(OLD))
from metrics import np
ROOT=c.ROOT
def csvrows(p):return list(csv.DictReader(p.open()))
def writecsv(p,rows):
 if rows:
  with p.open('w') as f:
   w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def waveform_records(path):
 rows=[];sample={}
 for line in path.read_text().splitlines():
  if line.startswith('#'):
   if sample:rows.append(sample)
   sample={'cycle':int(line[1:])//10}
  elif line.startswith('b') and sample:
   val,key=line[1:].split()
   sample[{'!':'state','"':'pending','#':'valid','$':'k'}[key]]=int(val,2)
 if sample:rows.append(sample)
 return rows
def finish():
 from rocket_sweep import allrows,tables
 timing=json.loads((ROOT/'rocket_timing_trace_analysis.json').read_text())
 assert all(m['odd_pair_differences']==0 and m['testdriver_ticks_per_accelerator_cycle']==2 for m in timing['trace_metadata'].values())
 assert timing['delta']['4']['samples']==1878
 assert timing['delta']['4']['category_tail_column_done']==32
 assert timing['delta']['4']['category_wait_buffer']==1846
 rows=allrows();expected=set(itertools.product([(4,4,4),(8,4,4),(8,8,2),(16,4,2)],[8,4,2],['OFF','ON'],['Q','K_V','O','GATE_UP','DOWN']))
 got={((r['B'],r['RF'],r['YS']),r['W'],r['scaling'],r['projection']) for r in rows}
 assert len(rows)==120 and got==expected,f'Rocket matrix incomplete: {len(rows)}/120'
 assert all(r['simulator_exit']==0 and r['arithmetic_mismatches']==0 for r in rows)
 identity=[]
 for r in rows:
  mode='scaled' if r['scaling']=='ON' else 'unscaled'
  ident=f"B{r['B']}_RF{r['RF']}_YS{r['YS']}_ID8_{mode}_W{r['W']}_{r['projection']}"
  f=ROOT/'raw/rocket'/ident;assert c.sha(f/'output.bin')==r['output_sha256']
  archived_sha=c.sha(OLD/'runs/main'/ident/'output.bin')
  identity.append(dict(case=ident,rocket_output_sha256=r['output_sha256'],archived_rounded_output_sha256=archived_sha,identical=r['output_sha256']==archived_sha))
  assert r['total']==sum(r[k] for k in ['load_x','generate_brams','load_w_and_select','store_o'])
 writecsv(ROOT/'rounded_output_identity.csv',identity)
 boundary=json.loads((ROOT/'cross_boundary_retirement_comparison.json').read_text())
 changed={r['case'] for r in identity if not r['identical']}
 assert len(changed)==10 and changed=={r['case'] for r in boundary}
 assert all(r['same_per_output_operand_multiset'] and r['initialization_delta_zero_and_scales_finite_verified'] and r['rocket_arithmetic']['arithmetic_bit_mismatches']==0 for r in boundary), 'Unexplained cross-boundary output difference'
 writecsv(ROOT/'cross_boundary_numerical_comparison.csv',[dict(case=r['case'],outputs_differing=r['outputs_differing'],retirement_records=r['retirement_records'],ordered_operand_mismatches=r['ordered_operand_mismatches'],same_per_output_operand_multiset=r['same_per_output_operand_multiset'],**r['cross_boundary_metrics']) for r in boundary])
 tables();weighted=csvrows(ROOT/'weighted_projection_cycles.csv');assert len(weighted)==24
 assert all(int(r['cases'])==5 and int(r['calls'])==196 for r in weighted)
 controlled=csvrows(ROOT/'exact_vs_rounded_cycles.csv')
 controlled=[r for r in controlled if r.get('boundary','')!='Rocket']
 for r in controlled:
  r['boundary']='Fixed six-cycle TileLink'
  assert int(r['delta_total'])==(int(r['k_windows']) if r['scaling']=='OFF' else 0)
 for path,label,k,n in [('rocket_exact_vs_rounded_control.json','small',64,8),('rocket_full_shape_control.json','full_Q',1024,2048)]:
  info=json.loads((ROOT/path).read_text())
  if label=='small':e,z=info;exact,rounded=e,z
  else:exact,rounded=info['exact'],info['rounded']
  controlled.append(dict(B=8,RF=4,YS=4,DMA_ID=8,R=4,K=k,N=n,W=8,scaling='OFF',k_windows=k//32,boundary='Rocket',scope=label,**{f'exact_{s}':exact[s] for s in ['load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select','total']},**{f'rounded_{s}':rounded[s] for s in ['load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select','total']},**{f'delta_{s}':rounded[s]-exact[s] for s in ['load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select','total']}))
 writecsv(ROOT/'exact_vs_rounded_cycles.csv',controlled)
 maps=json.loads((ROOT/'ppa_off_module_map_comparison.json').read_text())
 assert len(maps)==4 and all(not r['different'] and not r['reference_only'] and not r['current_only'] and r['accelerator_top_identical'] for r in maps)
 compat=json.loads((ROOT/'cache/ppa_compat_pending.json').read_text())
 for r in compat:
  r['cycle_boundary']='Rocket controller-active PC_*; Chipyard mm_magic_t functional memory; no +dramsim'
  if r['scaling']=='OFF':
   m=next(x for x in maps if (x['B'],x['RF'],x['YS'])==(r['B'],r['RF'],r['YS']))
   r['core_compatible']='YES';r['normalized_modules_matched']=m['matched_modules'];r['normalized_modules_compared']=m['reference_modules']
  else:assert r['all_source_hashes_identical']
 writecsv(ROOT/'cycle_ppa_compatibility.csv',compat)
 events=[]
 for kind in ['exact','rounded']:
  points=waveform_records(ROOT/f'raw/controlled/{kind}_W8_K96/controller.vcd')
  active=[]
  for point in points:
   if point.get('state')==4:active.append(point)
   elif active:
    events.append(dict(arithmetic=kind,k_start=active[0]['k'],selection_entry=active[0]['cycle'],selection_exit=point['cycle'],state_cycles=len(active),last_valid=max((v['cycle'] for v in active if v.get('valid')),default=-1),last_pending=max((v['cycle'] for v in active if v.get('pending')),default=-1)))
    active=[]
 writecsv(ROOT/'waveform_window_events.csv',events)
 # Preserve true elaboration overrides and firmware fixtures as visible source.
 cfg=ROOT/'configurations';cfg.mkdir(exist_ok=True)
 source=next((OLD/'build').glob('classpath*/RoundedConfigs.scala'));shutil.copy2(source,cfg/source.name)
 for f in (ROOT/'cache').rglob('PublicationExact*.scala'):shutil.copy2(f,cfg/f.name)
 fixture=ROOT/'fixtures';fixture.mkdir(exist_ok=True)
 for f in (OLD/'reference_sources/harness').glob('*'):
  if f.is_file():shutil.copy2(f,fixture/f.name)
 commands=[]
 for f in sorted((ROOT/'raw').rglob('*.command.json')):
  value=f.read_text()
  for a,b in [(str(OLD),'$ACCURACY_ROOT'),(str(ROOT),'$CYCLE_ROOT'),(str(c.CY),'$CHIPYARD_ROOT')]:value=value.replace(a,b)
  commands.append(dict(case=str(f.relative_to(ROOT)),command=json.loads(value)))
 c.save(ROOT/'REPRODUCTION_COMMANDS.json',commands)
 facts=dict(rocket_cases=120,rocket_outputs_identical_to_archived_rounded=110,retirement_order_sensitive_cases=10,reused_rocket=sum(r['evidence_origin']=='REUSED_MATCHED' for r in rows),new_rocket=sum(r['evidence_origin']=='NEW' for r in rows),tilelink_supplemental_cases=120,controlled_pairs=len(controlled),arithmetic_mismatches=sum(r['arithmetic_mismatches'] for r in rows),unexpected_nan=sum(r['unexpected_nan'] for r in rows),unexpected_inf=sum(r['unexpected_inf'] for r in rows),ppa_configurations_verified=8,unscaled_normalized_modules=sum(r['matched_modules'] for r in maps),production_rtl_modified=False,vivado_runs=0)
 c.save(ROOT/'validation_summary.json',facts)
 plots(weighted,events)
 documents(facts,controlled,weighted,compat)
 print(json.dumps(facts,indent=2),flush=True)
def plots(weighted,events):
 os.environ['MPLCONFIGDIR']=str(ROOT/'cache/matplotlib')
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 plt.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
 out=ROOT/'figures';out.mkdir(exist_ok=True)
 def save(fig,name):
  for ext in ['pdf','svg','png']:fig.savefig(out/f'{name}.{ext}',dpi=600,bbox_inches='tight')
  for svg in out.glob(name+'.svg'):
   svg.write_text(''.join(line.rstrip()+'\n' for line in svg.read_text().splitlines()))
  plt.close(fig)
 cfgs=[(4,4,4),(8,4,4),(8,8,2),(16,4,2)]
 fig,axes=plt.subplots(1,2,figsize=(7.2,3.3),sharey=True,constrained_layout=True)
 for ax,mode in zip(axes,['OFF','ON']):
  for i,bits in enumerate([8,4,2]):
   vals=[int(next(r for r in weighted if (int(r['B']),int(r['RF']),int(r['YS']),int(r['W']),r['scaling'])==(*cfg,bits,mode))['total'])/1e6 for cfg in cfgs]
   ax.bar(np.arange(4)+(i-1)*.24,vals,width=.23,label=f'W{bits}')
  ax.set_xticks(range(4),['4/4/4','8/4/4','8/8/2','16/4/2'],rotation=25);ax.set_xlabel('B/RF/YS');ax.set_title('Group scaling '+mode);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
 axes[0].set_ylabel('196-call Rocket active cycles (million)');axes[1].legend(frameon=False)
 save(fig,'rounded_rocket_projection_cycles')
 fig,ax=plt.subplots(figsize=(6,2.4),constrained_layout=True)
 for y,kind in enumerate(['exact','rounded']):
  group=sorted([r for r in events if r['arithmetic']==kind],key=lambda r:r['k_start']);last=group[-1]
  ax.broken_barh([(0,last['state_cycles'])],(y-.22,.44),facecolors=['#0072B2' if y==0 else '#D55E00'])
  ax.annotate(f"{last['state_cycles']} cycles",(last['state_cycles'],y),xytext=(5,0),textcoords='offset points',va='center')
 ax.set_yticks([0,1],['Exact','Rounded']);ax.set_xlabel('Cycles from final K-window selection-state entry');ax.set_xlim(0,max(r['state_cycles'] for r in events)*1.25)
 save(fig,'controlled_final_window_drain')

 # Separate intrinsic retirement drain from phase-dependent memory waiting.
 trace=csvrows(ROOT/'rocket_timing_trace_by_window.csv')
 trace=[r for r in trace if int(r['state'])==4]
 ks=sorted({int(r['k']) for r in trace});assert len(ks)==32
 waits=[];tails=[];totals=[]
 for k in ks:
  e=next(r for r in trace if r['arithmetic']=='exact' and int(r['k'])==k)
  z=next(r for r in trace if r['arithmetic']=='rounded' and int(r['k'])==k)
  delta=lambda key:int(z.get(key) or 0)-int(e.get(key) or 0)
  waits.append(delta('category_wait_buffer'));tails.append(delta('category_tail_column_done'));totals.append(delta('samples'))
 assert sum(waits)==1846 and sum(tails)==32 and sum(totals)==1878
 fig,axes=plt.subplots(2,1,figsize=(7.2,4.2),sharex=True,constrained_layout=True)
 axes[0].bar(range(32),waits,color='#0072B2')
 axes[0].axhline(0,color='black',lw=.6);axes[0].set_ylabel('DMA/buffer-wait delta\n(cycles)')
 axes[1].plot(range(32),np.cumsum(totals),color='#D55E00',label='Measured combined-state delta')
 axes[1].plot(range(32),np.cumsum(tails),'--',color='#555555',label='Intrinsic drain only')
 axes[1].set_ylabel('Cumulative extra cycles');axes[1].set_xlabel('K-window index (32 terms per window)')
 axes[1].legend(frameon=False,fontsize=8)
 for ax in axes:ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
 save(fig,'rocket_window_cycle_decomposition')
 (ROOT/'FIGURE_CAPTIONS.md').write_text("""# Figure captions

1. **Rounded Rocket projection cycles.** Hardware controller-active cycles for the 196-call five-projection estimate, R4 and ID8, under one documented Rocket/functional-memory environment. Bars distinguish W8/W4/W2. Group scaling is disabled or deferred at full YS. These are synthetic projection estimates, not complete model latency.
2. **Controlled final-window drain.** Selection-state duration in the last K window of the fixed-six-cycle TileLink W8/K96/N8 control. The rounded subtotal retirement stage adds one final drain cycle.
3. **Rocket window-cycle decomposition.** Same-source, same-firmware B8/RF4/YS4 W8/R4/K1024/N2048 unscaled control. The top panel shows the change in cycles waiting for the selected weight buffer with outstanding DMA. The bottom panel separates the measured combined-state delta from the one-cycle-per-window drain. Thirty-two drain cycles and 1,846 additional wait cycles yield 1,878 combined-state cycles; load/store changes give 1,881 total cycles. Raw TestDriver ticks are normalized to accelerator clocks only after checking every paired sample.
""")

def documents(facts,controlled,weighted,compat):
 full=json.loads((ROOT/'rocket_full_shape_control.json').read_text())
 small=json.loads((ROOT/'rocket_exact_vs_rounded_control.json').read_text())
 table=['| B/RF/YS | Scaling | W8 cycles | W4 cycles | W2 cycles |','|---|---|---:|---:|---:|']
 for b,rf,ys in [(4,4,4),(8,4,4),(8,8,2),(16,4,2)]:
  for mode in ['OFF','ON']:
   values=[int(next(r for r in weighted if (int(r['B']),int(r['RF']),int(r['YS']),int(r['W']),r['scaling'])==(b,rf,ys,w,mode))['total']) for w in [8,4,2]]
   table.append(f"| {b}/{rf}/{ys} | {mode} | "+' | '.join(f'{v:,}' for v in values)+' |')
 (ROOT/'PUBLICATION_TABLES.md').write_text('# Rounded Rocket projection cycles\n\n'+'\n'.join(table)+'\n\n196 weighted calls, R4, ID8; controller-active counters in one Rocket memory environment. These are not end-to-end inference or host invocation cycles. Stage weighting is 28Q+56KV+28O+56Gate/Up+28Down. Logical work is 1,761,607,680 MACs. Counter load_w overlaps selection: total uses load_x+generate_brams+load_w_and_select+store_o.\n')
 root=f"""# Rounded versus exact cycle root cause

## Controlled evidence

The 15 same-source unscaled TileLink pairs add exactly one controller cycle per K window when ROUNDED_ACCUMULATION is enabled. The 18 scaled full-YS pairs have identical stage and total counters across W8/W4/W2 and G32/G64/G128. All controlled outputs match the bounded exact dyadic reference; this is not a general numerical-equivalence claim.

The Rocket control uses one identical ELF and dependency generator: exact {small[0]['total']} versus rounded {small[1]['total']} active cycles for K64, two windows. Load/generation/store counts match. A full Q-shaped matched pair additionally gives exact {full['exact']['total']:,}, rounded {full['rounded']['total']:,}, delta {full['delta']['total']:+,}; 32 K windows. Full stage deltas are in rocket_full_shape_control.json and exact_vs_rounded_cycles.csv.

## RTL mechanism and waveform

Unscaled rounded mode registers the RNE subtotal and matching column/first/row/window-last tags. roundedPending is delayed one clock after selectionValid(3). The controller finishes a window on roundedPending && roundedWindowLast, whereas exact mode finishes on selectionWindowLast. The extra retirement stage is overlapped while issuing contributions, but the final window drain must complete before changing the K window or exposing output to DMA.

The separate select_accumulate counter counts the union of live selection stages, including roundedPending. Its increase can exceed the total-state increase because isolated pipeline bursts also acquire a tail. Never add load_w and select_accumulate to obtain total; they overlap. waveform_window_events.csv and raw/controlled/*/controller.vcd show actual state, last-stage valid, pending and K-window transitions. The timing plot is in clock cycles, not a physical FPGA frequency measurement.

For the full-Q Rocket pair, read-only controller traces exactly reproduce both previous totals. TestDriver ticks at twice the accelerator frequency; every even/odd sample pair is checked for identical fields before retaining one sample per accelerator cycle. The combined load/select state expands by 1,878 cycles: 32 extra final-drain cycles plus 1,846 additional cycles with the selected weight buffer not ready and outstanding DMA requests. The number of selection issues and DMA responses is unchanged. Load-X decreases by one and output storage increases by four, giving the total delta of 1,881. At K=0 the combined-state delta is one cycle; at K=160 it is 689 (one drain plus 688 buffer-wait cycles). Later request/response phases therefore amplify or sometimes hide the intrinsic tail. The trace localizes the amplification to DMA/buffer waiting; it does not uniquely attribute that waiting to a particular interconnect arbiter. Host serial-TileLink traffic is observable and phase-dependent, but its transaction count alone does not establish causality. rocket_timing_trace_by_window.csv and rocket_timing_trace_analysis.json preserve the complete decomposition. No random DRAM latency is involved: these commands omit +dramsim and use the mm_magic_t functional-memory implementation.

Full-parallel group scaling keeps the existing scale-read/retirement register boundaries. Fragment conversion/FMA changes the arithmetic payload and output storage width; it does not add a schedule stage in these configurations. This conclusion is scoped to GROUP_SCALE_YS=YS and the tested dense options, not every optional implementation.

The complete Rocket sweep also identified ten memory-boundary-sensitive numerical output sets, all scaled W8/YS2. Full fragment-operand multisets match the accelerator-only archive while retirement order differs; actual-order arithmetic replay passes. See NUMERICAL_BOUNDARY_NOTE.md before interpreting numerical comparisons.

## Historical 11-case mismatch

All 11 historical Rocket totals differ despite matching operand/reference and harness hashes. B8/RF4/YS4 W8 totals are 298,512,872 exact and 293,939,296 rounded: a cross-build difference of -1.53%, not an isolated rounding speedup.

For the Q projection alone, archived exact is 1,448,502 cycles and fresh matched exact is 1,406,832: a build/environment difference of -41,670 cycles while retaining exact accumulation. Fresh rounded is 1,408,713. The historical -39,789-cycle difference therefore decomposes into -41,670 cross-build cycles plus +1,881 matched rounding cycles. This quantifies the confounding effect without identifying which individual historical build change caused it.

The exact archive is revision 9673f0b; rounded source is 19e3ea2/a6c2459, identical to standalone 13c701b. Six previously listed Scala hashes differ and a scale-multiplier source was added. Full generator JAR hashes differ. All 11 ELF hashes differ; link commands use different compiler/runtime installations and the rounded command explicitly includes a soft-libgcc archive. The C harness hash and rv64imac/LP64 flags match. Both run with +loadmem and without +dramsim. Byte-identical dependent classes, executable load images and historical runtime libraries cannot be established from the archived metadata alone.

The archived exact builder overlays configuration classes onto a prebuilt production JAR; it does not rebuild or validate production class bytes against its recorded Scala source hashes. Stale production classes therefore cannot be ruled out from the surviving provenance, but stale RTL is not proven. Different ELF hashes may also include non-loadable metadata; the original exact ELF is unavailable for segment-level comparison.

Therefore the historical negative delta cannot be uniquely assigned to rounding, source refactors, program layout or dependency/memory context. The matched experiments establish the intrinsic drain cost, and the new publication sweep supplies a single rounded build/environment. Historical results remain preserved and are not relabeled as same-build exact-versus-rounded data. No RTL defect was identified and no production RTL was changed.
"""
 (ROOT/'ROOT_CAUSE.md').write_text(root)
 cfg="""# Configuration and PPA compatibility

Cycle source: standalone main 13c701bce0dc2e45fd0dba9877b65ab35b2beae8. Its 13 Scala hashes match the frozen accuracy source and the measured rounded-scaled PPA source a6c24594e8198d00558e76a66256ac9cecf23bf1. Compiled RTL models are reused only with recorded source/configuration, library/simulator, dependency and host/input hashes.

All eight publication elaborations use Rin4/Cin3072/Cout3072, FP32 inputs/output, WBitWidth8/minWeightBits2, integer packing 16/8 (ignored numerically in FP mode), DMA ID8/8-byte beats, two weight buffers, DEBUG=true, ROUNDED_ACCUMULATION=true, GROUP_SCALE_ALIGNED=false, GROUP_SCALE_DEFERRED as listed, GROUP_SCALE_YS=YS. Sparsity, flexible grouping, burst and early-release experiments are disabled. Runtime W is 8/4/2; scaled G is 32/32/64.

Scaled PPA has exact 13/13 source identity and matching explicit parameters. Unscaled PPA was measured at older c1d7d78. That source had optional BRAM_OUTPUTS=true and older parameter names; the current source permanently selects the same SRAM path. Rather than assuming equivalence, the older source was elaborated under each matched geometry. All synthesized-visible modules, including generated memory .v files, match: 460/460, 500/500, 464/464 and 512/512. Module-name sets are identical. Comparison defines SYNTHESIS, leaves other conditional macros undefined, removes comments and whitespace, and compares module bodies. Detailed hashes and reproduction scripts are included. This is generated-RTL identity under the stated preprocessing, not new synthesis/formal timing evidence.

The PPA resource/power boundary includes its registered observable wrapper; Rocket counters use a full Chipyard test harness and its functional memory without +dramsim. These are different system contexts around a compatible accelerator core. Do not equate vectorless wrapper watts with Rocket GEMM energy, or infer board throughput/energy from the cycle table. PPA clock closure remains the archived 50-MHz measurement; no new Vivado job was launched.

Historical exact and rounded build differences and unverified dependency identity are in historical_build_comparison.json and historical_host_identity.json. The matched control pairs use the same generator dependencies, one ELF for the Rocket pair and the same operand/scale/memory settings, changing only the accumulation flag.
"""
 (ROOT/'CONFIGURATION_COMPARISON.md').write_text(cfg)
 readme=f"""# Publication cycle validation

Complete Rocket matrix: **120/120**; reused matched evidence: **{facts['reused_rocket']}**, newly executed: **{facts['new_rocket']}**. All guards/simulator exits and independent rounded retirement arithmetic checks passed. Of 120 Rocket output hashes, 110 match the accelerator-only archive. Ten scaled-W8/YS2 cases differ because the same fragment operands retire in different orders under the different memory timing. Complete operand-multiset equality and zero actual-order replay mismatches were verified; this is order-sensitive FP32 arithmetic, not a claim of invariant outputs across memory models. rounded_output_identity.csv, cross_boundary_numerical_comparison.csv and NUMERICAL_BOUNDARY_NOTE.md retain the findings. Numerical deviation from exact accumulation is reported separately; numerical evidence preserves all 280 stress-test NaNs and cancellation failures in the [compact accuracy branch](https://github.com/IoannouKon/LUMIXED/tree/research/rounded-accuracy-publication/verification/ROUNDED_NUMERICAL_ACCURACY).

Start with ROOT_CAUSE.md, CONFIGURATION_COMPARISON.md and PUBLICATION_TABLES.md. Rounded unscaled mode has an extra subtotal/drain stage; full-YS scaled mode showed cycle parity in controlled tests. Historical cross-revision negative differences are not evidence of an intrinsic rounding speedup.

The 120 projection error references reuse the original Python exact expected.bin bytes, previously corroborated byte-for-byte by the archived exact RTL outputs. No new 120-case exact campaign was run. Separately, this cycle investigation executed new exact counterparts for 33 small TileLink control pairs and two Rocket control pairs; the full-Q exact Rocket output also matched its archived mathematical reference. These new controls do not change the historical numerical archive's reference-provenance statements.

## Tables and scope

- rounded_publication_cycles.csv: all 120 Rocket hardware-counter records, outputs/input/firmware/simulator hashes and numerical diagnostics.
- weighted_projection_cycles.csv: 24 complete 196-call projection estimates.
- exact_vs_rounded_cycles.csv: controlled same-source pairs with explicit memory boundary.
- cycle_ppa_compatibility.csv: eight configurations and their PPA identity checks.
- rounded_tilelink_cycles.csv / weighted_tilelink_cycles.csv: 120 supplementary fixed-six-cycle TileLink cases, **not substituted for Rocket cycles**.
- historical_rocket_cycle_comparison.csv / historical_*identity*.json: the original 11 cross-build comparisons.
- figures/: publication PDF/SVG/PNG; waveform_window_events.csv links the drain explanation to actual VCD transitions. rocket_timing_trace_by_window.csv and rocket_timing_trace_analysis.json decompose the independently reproduced full-Q difference.
- configurations/, fixtures/, *_manifest.json and source_comparison.json: source/configuration/testbench provenance.
- REPRODUCTION_COMMANDS.json: actual commands with expandable environment-root placeholders. operand_identity.csv verifies shared activation/weight bytes across all geometries and scaling modes, and shared scale bytes across scaled geometries.
- raw_evidence_index.csv / raw_evidence.sha256: separately stored large raw evidence. Compiled models, ELFs and caches are excluded from Git. Original RISC-V test images and exact reference bytes are retained only in the separate local raw archive; firmware_evidence_manifest.json records their hashes, original compile commands and configurations. These embedded test images contain the actual operand bytes and preserve host-layout effects on memory traffic.

The original 1.435-GiB numerical archive and branch 1755773a remain local and unchanged. New raw cycle evidence is separately archived; no previous result was overwritten. No production RTL, main branch or Vivado job was changed.

## Reproduction

Use a Chipyard 1.15.0-compatible workspace and the recorded Scala2.13.16/Chisel6.7.0/firtool1.75.0/Verilator5.022 dependencies. Set CHIPYARD_ROOT to that checkout and ACCURACY_ROOT to the separately restored numerical archive/workspace. Original source and compiled artifact hashes are recorded; binaries/toolchains are not distributed. Rebuild frozen generator/model and firmware dependencies when caches are absent before running the sweep.

From this directory, export CHIPYARD_ROOT and ACCURACY_ROOT, then use the prepared conda Python. SOTA_ROOT is required only when regenerating the historical-source audit.

```bash
    python build_control.py
    python cycle_run.py --controlled
    python build_scaled_control.py
    python run_scaled_control.py
    python rocket_control.py
    python rocket_full_shape_control.py
    python rocket_timing_trace.py
    python analyze_rocket_timing.py
    python rocket_sweep.py --worker A
    python rocket_sweep.py --worker B
    python compare_retirement_boundaries.py
    python finalize_cycle.py --archive /path/outside/repository/raw-evidence.tar.gz
    python review_publication.py --archive /path/outside/repository/raw-evidence.tar.gz
```

The two sweep workers own disjoint geometry sets; completion is determined from validated per-case records. Finalization reconstructs tables from those records, checks completeness/hashes/arithmetic, and refuses an incomplete 120-case matrix. Historical helper scripts require the documented external runtime/compiler dependencies; actual commands and source fixtures permit rebuilding rather than silently regenerating different data. Use a fresh run root to preserve existing evidence. The optional fixed-memory supplement is cycle_run.py --sweep.

Firmware and DMA traffic phase can differ across geometries, precisions and scaling modes even with identical operand bytes. The table therefore reports each manifested Rocket execution environment; cross-mode differences are not isolated scaling-overhead measurements. The flag-only paired experiments provide that separate controlled comparison.

The cycle total is load_x + generate_brams + load_w_and_select + store_o. Load-W and selection overlap; do not sum them separately. These are synthetic GEMM projection estimates and controller-active windows, not host invocation, end-to-end model time or equal-quality inference claims.
"""

 boundary=json.loads((ROOT/'cross_boundary_retirement_comparison.json').read_text())
 lines=['| Case | Changed output elements | Max abs vs direct TL | Relative L2 vs direct TL | Max ULP |',
        '|---|---:|---:|---:|---:|']
 for r in boundary:
  m=r['cross_boundary_metrics']
  lines.append(f"| {r['case']} | {r['outputs_differing']} / {m['elements']} | {m['max_abs']:.9g} | {m['relative_l2']:.9g} | {m['ulp_max']} |")
 note="""# Numerical sensitivity to the memory/retirement boundary

## Finding

All 120 Rocket cases pass independent FP32 retirement arithmetic replay with zero mismatches. Output hashes match the accelerator-only numerical archive in 110 cases. The ten exceptions are all five scaled W8 projections on B8/RF8/YS2 and B16/RF4/YS2. Their original and new outputs, metrics and retirement traces are preserved; no numerical tolerance or archived result was changed.

## Cause established from existing traces

GroupScaleEngine.scala connects per-bank fragment FIFOs through an RRArbiter. Different bank arrival/queue availability under Rocket versus ordered six-cycle TileLink memory changes arbitration and the per-output retirement order. Rounded accumulation uses FP32 FMA in that actual order. FP32 addition/FMA accumulation is non-associative.

For every affected output, comparison of the complete recorded traces verifies the same fragment-operand multiset, but different ordered sequences. A zero-delta initialization token carries a timing-dependent finite scale sideband. Its scale is mathematically immaterial; the analysis verifies zero delta and finite scales before normalizing only that initializer sideband. Every raw token remains archived, including these sidebands. No nonzero fragment or unfavorable output is removed.

Thus both boundaries sum the same exact mathematical fragment products, but round them in different orders. Independent replay matches every observed Rocket FMA step and final output bit pattern. This supports arithmetic correctness for the observed operations and localizes the cross-boundary discrepancy to ordering. It does not by itself independently re-derive every fragment from original activations/weights; original fragment/reference checks and provenance remain in the numerical archive.

## Measured differences

The following comparison is Rocket rounded versus the archived direct-TileLink rounded result, not versus exact accumulation. Numerical deviation versus the exact reference is separately included in rounded_publication_cycles.csv and each raw numerical.json.

"""+'\n'.join(lines)+"""

All affected outputs are finite; no new unexpected NaN or Inf is present in the 120 projection cases. The 280 NaNs and cancellation failures in the original numerical stress study remain preserved and are not superseded by this bounded projection workload.

## Publication recommendation

Report numerical results with their memory model and actual fragment retirement trace. State zero bit mismatches for independent replay of observed rounded arithmetic, not bit-invariant output across arbitrary DMA timing. Do not treat the accelerator-only numerical archive as a byte-identical Rocket output oracle for these ten cases. Use the new Rocket numerical metrics when presenting the Rocket cycle dataset.

This existing order sensitivity is not evidence of an incorrect FP32 FMA or loss/duplication of fragments in the compared runs. No production RTL defect requiring a patch was identified here, and no RTL was changed. Enforcing an invariant order would be a separate architectural decision outside this publication-validation task.
"""
 (ROOT/'NUMERICAL_BOUNDARY_NOTE.md').write_text(note)

 (ROOT/'README.md').write_text(readme)
def archive(target):
 assert not target.exists(),'Refusing to overwrite an existing evidence archive'
 target.parent.mkdir(parents=True,exist_ok=True)
 entries=[]
 with tarfile.open(target,'w:gz',compresslevel=1) as tar:
  for f in sorted((ROOT/'raw').rglob('*')):
   if not f.is_file() or f.suffix in {'.o','.jar','.pyc'}:continue
   rel=str(f.relative_to(ROOT));entries.append(dict(path=rel,bytes=f.stat().st_size,sha256=c.sha(f)));tar.add(f,arcname=rel,recursive=False)
 writecsv(ROOT/'raw_evidence_index.csv',entries)
 (ROOT/'raw_evidence.sha256').write_text(c.sha(target)+'  '+target.name+'\n')
 c.save(ROOT/'raw_archive.json',dict(filename=target.name,bytes=target.stat().st_size,sha256=c.sha(target),files=len(entries),stored_separately=True,simulator_build_artifacts_excluded=True,riscv_firmware_for_cycle_reproduction_included=True))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path);a=p.parse_args();finish()
 if a.archive:
  from preserve_cycle_inputs import preserve
  preserve();archive(a.archive)
