#!/usr/bin/env python3
"""Detached resumable 30-case R=1 parallelism redistribution experiment.
Uses the unchanged matched-benchmark elaborator, driver, fixtures and reference.
"""
import argparse, csv, fcntl, hashlib, importlib.util, json, os, re, subprocess, sys, time, traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
TOOLS=REPO/'research/KU_LEUVEN_MATCHED_BENCHMARK/tools'
BASE=REPO/'research/KU_LEUVEN_MATCHED_BENCHMARK/results'
CY=Path('/home/kioannou/Projects/chipyard-workspace/chipyard')
OUT=Path('/home/kioannou/ku-leuven-r1-build')
COUNTS={'Q':28,'KV':56,'O':28,'GateUp':56,'Down':28}
POINTS=[('compactr1','int',(16,8,1),'compact','ku2'),
        ('wider1','int',(32,4,1),'wide','ku4'),
        ('compactr1','fp32',(16,8,1),'compact','ku2')]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,data):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(p)
def load(p): return json.loads(Path(p).read_text())
def csvrows(p):
 with Path(p).open(newline='') as f: return list(csv.DictReader(f))
def writecsv(p,rows):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj
def state(status,**kw): save(OUT/'status.json',dict(state=status,time_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw))
def capture(argv): return subprocess.check_output(list(map(str,argv)),stderr=subprocess.STDOUT).decode().strip()
def provenance():
 old=load(BASE/'provenance.json')
 sources={p.name:sha(p) for p in sorted((REPO/'src/main/scala').glob('*.scala'))}
 for geom,fmt,_,baseline,_ in POINTS:
  assert sources==old['lumixed'][f'lumixed-{baseline}-{fmt}']['source_sha256'],'Frozen production source mismatch'
  assert sha(CY/'.classpath_cache/chipyard.jar')==old['lumixed'][f'lumixed-{baseline}-{fmt}']['chipyard_jar_sha256']
 assert sha(CY/'.classpath_cache/tapeout.jar')==old['tapeout_jar_sha256']
 assert sha(CY/'generators/chipyard/src/main/scala/config/LUMIXEDConfigs.scala')==old['configuration_source_sha256']
 assert capture(['verilator','--version'])==old['verilator']
 assert old['lumixed_scala_chisel']==['2.13.16','6.7.0']
 p=dict(base_research_commit='2b59d00abfb51576396cd8d90342f7f7d4d521ea',
        production_revision=old['lumixed_source_revision'],production_source_sha256=sources,
        baseline_provenance_sha256=sha(BASE/'provenance.json'),
        driver_sha256=sha(TOOLS/'lumixed_driver.cpp'),io_sha256=sha(TOOLS/'bench_io.hpp'),
        benchmark_sha256=sha(TOOLS/'benchmark.py'),elaborator_sha256=sha(TOOLS/'elaborate_lumixed.py'),
        sweep_sha256=sha(__file__),verilator=capture(['verilator','--version']),
        java=capture(['java','-version']),firtool=capture(['firtool','--version']),
        chipyard_jar_sha256=sha(CY/'.classpath_cache/chipyard.jar'),
        tapeout_jar_sha256=sha(CY/'.classpath_cache/tapeout.jar'),
        baseline_csv_sha256={f:sha(BASE/f) for f in ['int-qwen.csv','fp32-qwen.csv']},
        parameters=dict(DMA_ID=8,DMA_Bytes=8,W_BUFFS=2,Rin=4,Cin=3072,Cout=3072,
         ROUNDED_ACCUMULATION=False,GROUP_SCALE_ALIGNED=False,GROUP_SCALE_DEFERRED=False,
         runtime_weight_bits=2,ternary_values=[-1,0,1],R=[1,4],service_latency=1),
        measurement='Unchanged native-interface driver; reset/configuration through final DMA response; not Rocket system cycles',
        no_Vivado=True,no_production_RTL_changes=True)
 save(ROOT/'source_manifest.json',p)
 return p

def valid_case(path,bench,baseline,geom,fmt,shape,r,k,n):
 if not path.exists(): return None
 row=load(path)
 if row.get('status')!='PASS' or row.get('bit_mismatches')!=0: return None
 d=OUT/'fixtures'/f'{shape}-{r}-{k}-{n}-{fmt}-balanced'
 files,hashes,_=bench.fixture(d,r,k,n,fmt,'balanced')
 if any(row.get(key)!=value or baseline.get(key)!=value for key,value in hashes.items()): return None
 out=d/f'lumixed-{geom}-1.output'
 if not out.exists() or sha(out)!=row.get('output_sha256'): return None
 if bench.check_output(out.read_bytes(),files['expected'],fmt)[:2]!=(0,0): return None
 return row

def analyze(rows,failures):
 writecsv(ROOT/'results/projection_cycles.csv',rows)
 pairs=[];weighted=[]
 for row in rows:
  geom=row['engine'].split('-')[1];fmt=row['format'];r=str(row['r']);shape=row['workload']
  point=next(p for p in POINTS if p[0]==geom and p[1]==fmt)
  _,_,_,oldgeom,ku=point
  idx={(x['engine'],x['workload'],x['r']):x for x in csvrows(BASE/f'{fmt}-qwen.csv')}
  a=idx[(f'lumixed-{oldgeom}-1',shape,r)];b=idx[(ku,shape,r)]
  assert a['status']==b['status']=='PASS'
  for key in ['x_sha256','w2_sha256','ternary_sha256','expected_sha256','k','n']:
   assert str(row[key])==a[key]==b[key],key
  c=int(row['cycles']);oldc=int(a['cycles']);kuc=int(b['cycles'])
  pair=dict(format=fmt,configuration=geom,r=int(r),workload=shape,k=row['k'],n=row['n'],occurrences=COUNTS[shape],
   new_cycles=c,old_cycles=oldc,ku_cycles=kuc,old_configuration=oldgeom,ku_engine=ku,
   speedup_vs_old=oldc/c,speedup_vs_ku=kuc/c,cycle_change_pct=100*(c/oldc-1),
   bit_mismatches=row['bit_mismatches'],output_sha256=row['output_sha256'],baseline_output_match=row['output_sha256']==a['output_sha256'],
   load_x=int(row['load_x']),generate=int(row['generate']),select_with_pipe=int(row['select_with_pipe']),
   weight_select_overlap=int(row['weight_select_overlap']),window_without_selection=int(row['window_without_selection']),
   store_output=int(row['store_output']),unclassified_active=int(row['unclassified_active']),
   dma_pending_peak=int(row['dma_pending_peak']),dma_w_beats=int(row['dma_w_beats']),
   delta_load_x=int(row['load_x'])-int(a['load_x']),delta_generate=int(row['generate'])-int(a['generate']),
   delta_select_with_pipe=int(row['select_with_pipe'])-int(a['select_with_pipe']),
   delta_weight_select_overlap=int(row['weight_select_overlap'])-int(a['weight_select_overlap']),
   delta_store_output=int(row['store_output'])-int(a['store_output']))
  pairs.append(pair)
 for geom,fmt,_,_,_ in POINTS:
  for r in [1,4]:
   group=[p for p in pairs if p['configuration']==geom and p['format']==fmt and p['r']==r]
   if len(group)!=5: continue
   sums={key:sum(p[key]*p['occurrences'] for p in group) for key in ['new_cycles','old_cycles','ku_cycles','load_x','generate','select_with_pipe','weight_select_overlap','window_without_selection','store_output','unclassified_active']}
   weighted.append(dict(configuration=geom,format=fmt,r=r,projections=196,**sums,
     speedup_vs_old=sums['old_cycles']/sums['new_cycles'],speedup_vs_ku=sums['ku_cycles']/sums['new_cycles'],
     cycle_change_pct=100*(sums['new_cycles']/sums['old_cycles']-1)))
 if pairs: writecsv(ROOT/'results/comparison.csv',pairs)
 if weighted: writecsv(ROOT/'results/weighted_196_projection_cycles.csv',weighted)
 validation=dict(expected_cases=30,completed_cases=len(rows),failures=failures,
  bit_mismatches=sum(int(x['bit_mismatches']) for x in rows),
  baseline_output_hash_matches=sum(p['baseline_output_match'] for p in pairs),
  complete_weighted_comparisons=len(weighted),acceptance='Every output bit equals independent exact integer/dyadic reference; no tolerance',
  realistic_fp32_limitation='Identical existing dyadic FP32 operands, not a general FP32 accuracy campaign')
 save(ROOT/'results/validation.json',validation)
 lines=['# KU Leuven matched benchmark: R=1 redistribution','',
  f"Validated {len(rows)}/30 new cases; {len(failures)} failures; {validation['bit_mismatches']} bit mismatches.",'',
  'Unchanged production RTL, ternary operands, native host driver, deterministic memory latency 1, ID8 and numerical reference. Scaling and rounded accumulation OFF. Parent matched benchmark commit `2b59d00`. No Vivado.','',
  '| Configuration | Format | R | New cycles (196 projections) | Old cycles | KU cycles | Speedup vs old | Speedup vs KU |',
  '|---|---|---:|---:|---:|---:|---:|---:|']
 for w in weighted:
  lines.append(f"| {w['configuration']} | {w['format']} | {w['r']} | {w['new_cycles']:,} | {w['old_cycles']:,} | {w['ku_cycles']:,} | {w['speedup_vs_old']:.4f} | {w['speedup_vs_ku']:.4f} |")
 lines+=['','## Bottleneck analysis','',
  'Redistribution preserves physical B×YS lanes but changes banking and product-table construction. At R=1 all 16 or 32 lanes are active, versus 8 previously. At R=4 the new hardware serializes activation rows; resident cycle improvements are not guaranteed. Compare measured stage deltas rather than peak parallelism alone.','',
  '`comparison.csv` exposes load-X, table generation, selection/accumulation, combined weight/selection window, storage and DMA traffic. `window_without_selection` includes pipeline/tail/controller effects and is not an exclusive DMA-stall counter. Weight-load and selection overlap; do not add overlapping counters. No claim about causal DMA stalls beyond available instrumentation.','']
 for w in weighted:
  lines.append(f"- {w['configuration']} {w['format']} R={w['r']}: generation {w['generate']:,}; selection {w['select_with_pipe']:,}; combined window {w['weight_select_overlap']:,}; nonselection window {w['window_without_selection']:,}; load-X {w['load_x']:,}; storage {w['store_output']:,} cycles (196 projections).")
 lines+=['','## Validation and limitations','',
  'All output elements are saved locally. Independent NumPy int64 matmul establishes exact INT32 references. The matched FP32 operands are integers scaled by 2^-8; every intermediate is exactly representable. Complete FP32/INT32 output bit patterns are checked, including signed zero. Input/ternary/reference hashes must equal the corresponding frozen baseline, and unchanged driver/source/dependency hashes are checked before building.','',
  'Native-interface resident cycles are not end-to-end software/Rocket inference performance. KU and LUMIXED retain their documented native data interfaces. No measured area, timing, power or DSP savings are implied. R=4 serialization and wide-bank generation cost may offset R=1 gains. Unfavorable outcomes remain included.','',
  'Large RTL, compiled simulators, fixtures, raw outputs and logs remain under the local build directory; compact source/manifests/CSVs/plots are under this branch. See README.md and source_manifest.json.']
 if failures: lines+=['','## Failures','',json.dumps(failures,indent=2)]
 (ROOT/'REPORT.md').write_text('\n'.join(lines)+'\n')
 try:
  import matplotlib;matplotlib.use('Agg')
  import matplotlib.pyplot as plt
  plt.rcParams.update({'font.family':'serif','font.size':10,'pdf.fonttype':42,'ps.fonttype':42})
  fig,axes=plt.subplots(1,2,figsize=(8,3),layout='constrained')
  for ax,r in zip(axes,[1,4]):
   data=[w for w in weighted if w['r']==r];x=list(range(len(data)))
   ax.bar([i-.18 for i in x],[w['speedup_vs_old'] for w in data],width=.36,label='vs original LUMIXED')
   ax.bar([i+.18 for i in x],[w['speedup_vs_ku'] for w in data],width=.36,label='vs KU Leuven')
   ax.axhline(1,color='black',linestyle='--',linewidth=.8);ax.set_xticks(x,[w['configuration']+'\n'+w['format'] for w in data]);ax.set_title(f'R = {r}');ax.set_ylabel('Weighted cycle speedup');ax.spines[['top','right']].set_visible(False)
  axes[0].legend(fontsize=7)
  (ROOT/'figures').mkdir(exist_ok=True)
  for ext in ['png','pdf','svg']:fig.savefig(ROOT/f'figures/weighted_speedup.{ext}',dpi=300)
  plt.close(fig)
 except ImportError as e:
  save(ROOT/'plot_error.json',{'error':str(e)})
  raise

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 lock=(OUT/'sweep.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 state('PREFLIGHT',pid=os.getpid(),completed=0,total=30)
 prov=provenance()
 bench=module('matched_benchmark',TOOLS/'benchmark.py')
 elab=module('matched_elaborator',TOOLS/'elaborate_lumixed.py');elab.REPO=REPO
 rows=[];failures=[]
 for geom,fmt,dims,oldgeom,ku in POINTS:
  engine=f'lumixed-{geom}-1';build=OUT/f'lumixed-{geom}-{fmt}'
  try:
   elab.CASES[geom]=dims;bench.GEOMETRIES[geom]=dims
   state('BUILDING',pid=os.getpid(),point=f'{geom}-{fmt}',completed=len(rows),total=30)
   manifest=build/'elaboration.json';expected=prov['production_source_sha256']
   reusable=manifest.exists()
   if reusable:
    info=load(manifest)
    assert info['source_sha256']==expected and (info['B'],info['RF'],info['YS'])==dims
    assert info['chipyard_jar_sha256']==prov['chipyard_jar_sha256']
    reusable=all((build/'rtl'/n).exists() and sha(build/'rtl'/n)==v for n,v in info['rtl_sha256'].items())
   if not reusable:
    sys.argv=['elaborate','--chipyard',str(CY),'--compiler-cache',str(CY.parent/'cache/coursier'),'--out',str(build),'--case',geom,'--format',fmt]
    elab.main()
   info=load(manifest)
   save(ROOT/f'manifests/{geom}-{fmt}.json',info)
   config=(build/'BenchmarkConfig.scala').read_text()
   (ROOT/'manifests'/f'{geom}-{fmt}.scala').write_text(config)
   # Compare every explicit configuration assignment to the actual archived constructor.
   original=(Path('/home/kioannou/ku-matched-build')/f'lumixed-{oldgeom}-{fmt}'/'BenchmarkConfig.scala').read_text()
   def assignments(s):return dict(re.findall(r'(\w+)\s*=\s*(false|true|\d+)',s))
   delta={k:(assignments(original).get(k),v) for k,v in assignments(config).items() if assignments(original).get(k)!=v}
   assert set(delta)=={'banks_per_row','parallel_rows','GROUP_SCALE_YS'},delta
   save(ROOT/f'manifests/{geom}-{fmt}-configuration_delta.json',delta)
   baseline={(x['workload'],int(x['r'])):x for x in csvrows(BASE/f'{fmt}-qwen.csv') if x['engine']==f'lumixed-{oldgeom}-1'}
   for shape,(k,n) in bench.SHAPES.items():
    for r in [1,4]:
     path=OUT/'cases'/f'{geom}-{fmt}-{shape}-R{r}.json'
     row=valid_case(path,bench,baseline[(shape,r)],geom,fmt,shape,r,k,n)
     if row is None:
      state('SIMULATING',pid=os.getpid(),case=path.stem,completed=len(rows),total=30)
      row=bench.execute(OUT,(shape,r,k,n),engine,fmt,'balanced')
      save(path,row)
      assert row['status']=='PASS' and row.get('bit_mismatches')==0,row
      row=valid_case(path,bench,baseline[(shape,r)],geom,fmt,shape,r,k,n)
      assert row is not None,'Output/input hash validation failed'
     d=OUT/'fixtures'/f'{shape}-{r}-{k}-{n}-{fmt}-balanced'
     files,_,_=bench.fixture(d,r,k,n,fmt,'balanced');(d/'expected').write_bytes(files['expected'])
     rows.append(row)
     writecsv(ROOT/'results/projection_cycles.csv',rows)
     state('RUNNING',pid=os.getpid(),completed=len(rows),total=30)
  except Exception:
   error=traceback.format_exc();print(error,flush=True)
   failures.append(dict(point=f'{geom}-{fmt}',error=error))
   save(OUT/'failures.json',failures)
 state('ANALYZING',pid=os.getpid(),completed=len(rows),total=30)
 analyze(rows,failures)
 # Assert production source content is unchanged at completion.
 assert {p.name:sha(p) for p in (REPO/'src/main/scala').glob('*.scala')}==prov['production_source_sha256']
 evidence={str(p.relative_to(OUT)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in OUT.rglob('*') if p.is_file() and (p.suffix in ['.output','.log','.json','.scala'] or p.name in ['x','w2','keys','expected']) and 'simulators' not in p.parts and 'classes' not in p.parts and p.name not in ['status.json','sweep.log','failures.json']}
 save(ROOT/'raw_evidence_index.json',evidence)
 success=len(rows)==30 and not failures
 state('COMPLETE' if success else 'FAILED',pid=os.getpid(),completed=len(rows),total=30,failures=len(failures))
 if not success: raise RuntimeError('Sweep incomplete; see preserved failures and resume after resolving blocker')

if __name__=='__main__':
 try: main()
 except Exception:
  print(traceback.format_exc(),flush=True)
  if (OUT/'status.json').exists():
   old=load(OUT/'status.json');state('FAILED',pid=os.getpid(),completed=old.get('completed',0),total=30,error='See sweep.log')
  sys.exit(1)
