#!/usr/bin/env python3
"""Resumable KU configuration sweep; execute detached using launch.py.
Only wrappers, feeders and key packing change. Upstream arithmetic is immutable.
"""
import csv,fcntl,hashlib,importlib.util,itertools,json,math,os,re,shutil,subprocess,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
BASE=REPO/'research/KU_LEUVEN_MATCHED_BENCHMARK'
LM=REPO/'research/KU_LEUVEN_R1_OPTIMIZATION'
OUT=Path('/home/kioannou/ku-configuration-sweep-build')
PIN=Path('/home/kioannou/ku-matched-build/ku-source')
REF=Path('/mnt/c/Users/k.ioannou/ternary-lut-dse-research')
UP=OUT/'upstream'
REV='d88efb3eb2e80b254d9523f3766eb67207ab6c7a'
FPREV='3bfc89bc5dfa8a9d958266d7a772c5d84c264018'
CONFIGS=[(2,4,2),(4,2,2),(4,1,4),(4,4,2),(4,2,4)]
COUNT={'Q':28,'KV':56,'O':28,'GateUp':56,'Down':28}
GIT='/mnt/c/Users/k.ioannou/AppData/Local/Programs/Git/cmd/git.exe'
WINREPO='E:\\Storage\\ChipyardSetup\\LUMIXED-ku-config-sweep'
PREFIX='research/KU_LEUVEN_CONFIGURATION_SWEEP/'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(x,indent=2)+'\n');t.replace(p)
def rows(p):
 with Path(p).open(newline='') as f:return list(csv.DictReader(f))
def writecsv(p,data):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 if not data:return
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');w.writeheader();w.writerows(data)
def status(state,**kw):save(OUT/'status.json',dict(state=state,pid=os.getpid(),updated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),total=50,completed=len(COMPLETED),**kw))
def capture(args,**kw):return subprocess.check_output(list(map(str,args)),stderr=subprocess.STDOUT,**kw).decode().strip()
def run(args,log,cwd=None,timeout=None):
 log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
 if log.exists():
  history=OUT/'attempts'/f'{time.time_ns()}-{log.name}';history.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(log,history)
 save(log.with_suffix('.command.json'),list(map(str,args)))
 with log.open('wb') as f:r=subprocess.run(list(map(str,args)),cwd=cwd,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
 if r.returncode:raise RuntimeError(f'{log}: process returned {r.returncode}; see preserved local log')
def git(*args):return capture([GIT,'-C',WINREPO,*args],env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GCM_INTERACTIVE':'Never'})
def module(path):
 spec=importlib.util.spec_from_file_location('matched',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
COMPLETED=[]

def encode(weights,mu):
 import numpy as np
 k,n=weights.shape;groups=(k+mu-1)//mu;terms=np.pad(weights,((0,groups*mu-k),(0,0))).astype(np.int16).reshape(groups,mu,n)
 raw=sum((1-terms[:,a,:])*(3**(mu-1-a)) for a in range(mu))
 border=(3**mu-1)//2;kb=border.bit_length()+1;flag=1<<(kb-1)
 keys=np.where(raw>border,(3**mu-1-raw)|flag,raw).astype(np.uint8)
 decoded=np.where(keys&flag,3**mu-1-(keys&(flag-1)),keys).astype(np.int16)
 assert np.array_equal(decoded,raw)
 for a in range(mu):assert np.array_equal(1-((decoded//(3**(mu-1-a)))%3),terms[:,a,:])
 return keys.tobytes(),kb

def encoding_test():
 import numpy as np
 tests=[]
 for mu in [2,4]:
  patterns=np.array(list(itertools.product([-1,0,1],repeat=mu)),dtype=np.int8).T
  data,kb=encode(patterns,mu)
  for acts in [np.array([-128,127,-128,127][:mu],dtype=np.int64),np.array([127]*mu,dtype=np.int64),np.array([-128]*mu,dtype=np.int64),np.arange(mu,dtype=np.int64)]:
   # Independent scalar radix-three decode; compare every one of 3**mu signed dots.
   for col,key in enumerate(data):
    sign=bool(key&(1<<(kb-1)));idx=key&((1<<(kb-1))-1)
    code=3**mu-1-idx if sign else idx
    ws=[1-(code//(3**(mu-1-a)))%3 for a in range(mu)]
    assert sum(int(acts[a])*ws[a] for a in range(mu))==sum(int(acts[a])*int(patterns[a,col]) for a in range(mu))
  tests.append({'mu':mu,'key_bits':kb,'patterns':3**mu,'activation_patterns':4,'status':'PASS'})
 save(ROOT/'results/key_encoding_validation.json',tests)

def preflight():
 assert git('branch','--show-current')=='research/ku-leuven-configuration-sweep'
 assert git('remote','get-url','origin')=='https://github.com/IoannouKon/LUMIXED.git'
 assert capture(['git','-C',PIN,'rev-parse','HEAD'])==REV
 assert capture(['git','-C',PIN,'status','--porcelain'])=='', 'Pinned upstream has modifications'
 assert capture(['git','-C',PIN/'chisel-float','rev-parse','HEAD'])==FPREV
 prod={p.name:sha(p) for p in (REPO/'src/main/scala').glob('*.scala')}
 assert prod==load(LM/'source_manifest.json')['production_source_sha256']
 source={str(p.relative_to(PIN)):sha(p) for p in PIN.glob('src/**/*.scala')}
 # Static support, not a claim of successful elaboration or numerical validation.
 support=[{'mu':m,'L':l,'J':j,'terms_per_cycle':m*l*j,'static_support':True,'key_bits':((3**m-1)//2).bit_length()+1,'table_entries_per_lut':(3**m-1)//2,'scheduled_cases':10} for m,l,j in CONFIGS]
 save(ROOT/'results/upstream_support.json',{'revision':REV,'configurations':support,'unsupported_static':[],
  'evidence':['MatMulTop accepts positive groupSize and L/J bounded by N_key/M_key','MatMulController accepts these L/J values; physical tile32 divisible by J','LUTGenCombV1MuAll implements both mu2 and mu>=3 without arithmetic edits','LUTGenUtil derives key widths: mu2=4, mu4=7; zero index 4/40'],
  'acceptance_gate':'Elaboration, exhaustive packing/HDL smoke and baseline-cycle cross-check required before accepting projected workload cycles'})
 p={'parent_commit':'6ace1ce03aa2b4bd706e36f25d39a846632e1c32','upstream_revision':REV,'fp_dependency_revision':FPREV,
  'upstream_scala_sha256':source,'production_lumixed_sha256':prod,'verilator':capture(['verilator','--version']),
  'baseline_results_sha256':{str(p.relative_to(REPO)):sha(p) for p in [BASE/'results/int-qwen.csv',BASE/'results/provenance.json',LM/'results/projection_cycles.csv',LM/'results/validation.json']},
  'harness_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'tools/EmitKUSweep.scala',ROOT/'tools/ku_sweep_driver.cpp',ROOT/'tools/bench_io.hpp',ROOT/'sweep.py',ROOT/'resume.sh',ROOT/'launch.py']},
  'upstream_arithmetic_modified':False,'measurement':'Same reset/start/done/readout native-interface boundaries as previous KU benchmark; physical output tile32; row/column tiling unchanged',
  'configuration_changes':'mu,L,J and benchmark-only activation/key port packing; INT8 ternary INT32; immutable weights and logical inputs',
  'tools':{'scala':'2.13.14','chisel':'6.4.0','firtool':'1.62.0'},'Vivado':False}
 save(ROOT/'source_manifest.json',p)
 assert p['verilator']==load(BASE/'results/provenance.json')['verilator']
 return p

def upstream():
 if not (UP/'.git').exists():
  run(['git','clone','--shared',PIN,UP],OUT/'clone.log')
  run(['git','-C',UP,'checkout','--detach',REV],OUT/'checkout.log')
 if not (UP/'chisel-float/.git').exists():
  run(['git','clone','--shared',PIN/'chisel-float',UP/'chisel-float'],OUT/'clone-fp.log')
  run(['git','-C',UP/'chisel-float','checkout','--detach',FPREV],OUT/'checkout-fp.log')
 assert capture(['git','-C',UP,'rev-parse','HEAD'])==REV
 assert capture(['git','-C',UP,'status','--porcelain'])==''

def elaborate(cfg,shapes):
 mu,l,j=cfg;specs=[f'{k}:{tile}:{mu}:{l}:{j}' for k,tile in shapes]
 missing=[s for s in specs if not (OUT/'rtl'/s.replace(':','-')/'KUSweep.sv').exists()]
 if missing:
  cache=REF/'target/lumixed-probe'
  cmd=['java','-XX:ActiveProcessorCount=2','-Xmx768m',f'-Dsbt.global.base={OUT}/sbt-global',f'-Dsbt.boot.directory={cache}/boot',f'-Dsbt.coursier.home={cache}/coursier','-Dsbt.override.build.repos=true',f'-Dsbt.repository.config=/home/kioannou/ku-matched-build/repositories','-jar','sbt/bin/sbt-launch.jar',f'set Compile / unmanagedSources += file("{ROOT}/tools/EmitKUSweep.scala")',f'runMain ternarylut.EmitKUSweep {OUT}/rtl '+' '.join(missing)]
  run(cmd,OUT/f'logs/elaborate-{mu}-{l}-{j}.log',cwd=UP,timeout=2400)
 for s in specs:
  d=OUT/'rtl'/s.replace(':','-');files=sorted(d.glob('*.sv'))
  assert (d/'KUSweep.sv').exists()
  save(ROOT/f'manifests/{s.replace(":","-")}.json',{'k':int(s.split(':')[0]),'physical_n':int(s.split(':')[1]),'mu':mu,'L':l,'J':j,'rtl_sha256':{p.name:sha(p) for p in files},'upstream_revision':REV,'wrapper_sha256':sha(ROOT/'tools/EmitKUSweep.scala')})

def simulator(cfg,k,tile):
 mu,l,j=cfg;tag=f'{k}-{tile}-{mu}-{l}-{j}';rtl=OUT/'rtl'/tag
 files=sorted(rtl.glob('*.sv'))+sorted(rtl.glob('*.v'))
 key=digest((json.dumps({p.name:sha(p) for p in files},sort_keys=True)+sha(ROOT/'tools/ku_sweep_driver.cpp')+sha(ROOT/'tools/bench_io.hpp')+capture(['verilator','--version'])).encode())
 d=OUT/'simulators'/tag;sig=d/'signature.json';exe=d/'obj/VBench'
 if not(sig.exists() and exe.exists() and load(sig)==key):
  (d/'obj/ku_sweep_driver.o').unlink(missing_ok=True)
  run(['verilator','--cc','--exe','--build','--timing','--assert','-Wno-fatal','--top-module','KUSweep','--prefix','VBench','--Mdir',d/'obj','-j','1','-CFLAGS','-O2 -std=c++17',*files,ROOT/'tools/ku_sweep_driver.cpp'],d/'build.log',timeout=1200)
  save(sig,key)
 return exe,key

def fixture(bench,shape,r,k,n,mu,dist):
 import numpy as np
 d=OUT/'fixtures'/f'{shape}-R{r}-K{k}-N{n}-{dist}';files,hashes,_=bench.fixture(d,r,k,n,'int',dist if dist!='exhaustive' else 'balanced')
 weights=np.frombuffer(files['ternary'],dtype=np.int8).reshape(k,n)
 if dist=='exhaustive':
  pats=np.array(list(itertools.product([-1,0,1],repeat=mu)),dtype=np.int8).T
  weights=pats[np.arange(k)%mu][:,np.arange(n)%(3**mu)].copy()
  acts=np.resize(np.array([-128,127,-127,126],dtype=np.int8),(r,k))
  files['x']=acts.tobytes();files['ternary']=weights.tobytes();files['expected']=(acts.astype(np.int64)@weights.astype(np.int64)).astype('<i4').tobytes()
  hashes={name+'_sha256':digest(value) for name,value in files.items()}
 payload,kb=encode(weights,mu)
 for name in ['x','expected','ternary']:(d/name).write_bytes(files[name])
 keyfile=d/f'keys-mu{mu}';keyfile.write_bytes(payload)
 return d,files,hashes,keyfile,kb

def execute(bench,cfg,shape,r,k,n,dist='balanced',tile=32,category='projection'):
 mu,l,j=cfg;tag=f'mu{mu}-L{l}-J{j}';case=f'{tag}-{shape}-R{r}-{dist}'
 d,files,hashes,keyfile,kb=fixture(bench,shape,r,k,n,mu,dist)
 exe,sig=simulator(cfg,k,tile);actual=d/f'{tag}.output';log=d/f'{tag}.log';record=OUT/'cases'/category/f'{case}.json'
 base={'configuration':tag,'mu':mu,'L':l,'J':j,'terms_per_cycle':mu*l*j,'format':'int','workload':shape,'r':r,'k':k,'n':n,'distribution':dist,'logical_macs':r*k*n,**hashes,'encoded_keys_sha256':sha(keyfile),'simulator_key':sig,'simulator_sha256':sha(exe),'physical_n':tile,'key_bits':kb}
 old=load(record) if record.exists() else {}
 valid=old.get('status')=='PASS' and all(old.get(f)==v for f,v in base.items()) and actual.exists() and sha(actual)==old.get('output_sha256')
 if not valid:
  if actual.exists():
   history=OUT/'attempts'/f'{time.time_ns()}-{actual.name}';history.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(actual,history)
  run([exe,r,k,n,tile,l,j,mu,1,d/'x',keyfile,actual],log,timeout=300)
 counters=json.loads(next(x for x in reversed(log.read_text().splitlines()) if x.startswith('{')))
 a=actual.read_bytes();mismatch,bit,maxabs=bench.check_output(a,files['expected'],'int')
 expected_retire=r*((n+tile-1)//tile)*(((k+mu-1)//mu+l-1)//l)*(tile//j)
 assert counters['retire_cycles']==expected_retire,(case,counters['retire_cycles'],expected_retire)
 assert counters['cycles']==counters['reset_cycles']+counters['core_cycles']+counters['readout_cycles']
 assert counters['scheduled_terms']==counters['retire_cycles']*mu*l*j
 row=dict(**base,**counters,status='PASS' if not bit else 'FAIL',mismatches=mismatch,bit_mismatches=bit,max_abs=maxabs,output_sha256=digest(a),
  total_utilization_pct=100*(r*k*n)/(mu*l*j*counters['cycles']),core_utilization_pct=100*(r*k*n)/(mu*l*j*counters['core_cycles']))
 save(record,row)
 assert mismatch==bit==0,(case,'numerical validation failed')
 return row

def adapter_checks(bench):
 results=[]
 # Exhaustive keys, signed INT8 extremes, zero matrices and odd-K/partial-column tails.
 for cfg in CONFIGS:
  mu,l,j=cfg;elaborate(cfg,[(17,8)])
  for r in [1,4]:results.append(execute(bench,cfg,'adapter-exhaustive',r,17,3**mu,'exhaustive',8,'adapter'))
  results.append(execute(bench,cfg,'adapter-zero',1,17,7,'zeros',8,'adapter'))
  results.append(execute(bench,cfg,'adapter-balanced',4,17,9,'balanced',8,'adapter'))
 # The repacked mu2 wrapper must reproduce original full workload counters exactly.
 old=rows(BASE/'results/int-qwen.csv')
 for cfg,engine in [((2,2,4),'ku2'),((2,4,4),'ku4')]:
  elaborate(cfg,[(1024,32)])
  for r in [1,4]:
   row=execute(bench,cfg,'KV',r,1024,1024,category='adapter-crosscheck')
   b=next(x for x in old if x['engine']==engine and x['workload']=='KV' and int(x['r'])==r)
   for field in ['x_sha256','ternary_sha256','expected_sha256','output_sha256','cycles','core_cycles','reset_cycles','retire_cycles','readout_cycles','activation_port_bytes','key_port_bits','distinct_activation_groups','scheduled_terms','invocations']:
    assert str(row[field])==b[field],('adapter compatibility',field,row[field],b[field])
   results.append(row)
 writecsv(ROOT/'results/adapter_validation.csv',results)
 save(ROOT/'results/adapter_validation.json',{'cases':len(results),'zero_bit_mismatches':True,'mu2_baseline_cycle_crosschecks':4,'key_patterns':'all 9/81 sign-index codes exercised; INT8 extrema and zero/tail fixtures','unchanged_measurement_boundaries':True})

def baseline_comparisons(new):
 old=rows(BASE/'results/int-qwen.csv')
 extra=[r for r in rows(LM/'results/projection_cycles.csv') if r['format']=='int']
 peers=[]
 for r in old+extra:
  assert r['status']=='PASS' and int(r['bit_mismatches'])==0
  engine=r['engine'];terms=(16 if engine=='ku2' else 32) if engine.startswith('ku') else (16 if 'compact' in engine else 32)
  peers.append(dict(configuration=engine,r=int(r['r']),workload=r['workload'],cycles=int(r['cycles']),nominal_terms=terms,
   active_terms=int(r['peak_scalar_terms']),x_sha256=r['x_sha256'],ternary_sha256=r['ternary_sha256'],expected_sha256=r['expected_sha256'],output_sha256=r['output_sha256'],source='archived'))
 comparisons=[]
 for a in new:
  for b in peers:
   if a['r']!=b['r'] or a['workload']!=b['workload']:continue
   for field in ['x_sha256','ternary_sha256','expected_sha256','output_sha256']:assert a[field]==b[field],field
   comparisons.append(dict(configuration=a['configuration'],peer=b['configuration'],r=a['r'],workload=a['workload'],terms_per_cycle=a['terms_per_cycle'],peer_nominal_terms=b['nominal_terms'],peer_active_terms=b['active_terms'],nominal_matched_parallelism=a['terms_per_cycle']==b['nominal_terms'],new_cycles=a['cycles'],peer_cycles=b['cycles'],speedup_peer_over_new=b['cycles']/a['cycles'],cycle_change_pct=100*(a['cycles']/b['cycles']-1)))
 weighted=[]
 allrows=peers+[dict(configuration=a['configuration'],r=a['r'],workload=a['workload'],cycles=a['cycles'],nominal_terms=a['terms_per_cycle'],active_terms=a['terms_per_cycle'],source='new') for a in new]
 for name in dict.fromkeys(a['configuration'] for a in allrows):
  for r in [1,4]:
   group=[a for a in allrows if a['configuration']==name and a['r']==r];assert len(group)==5
   cycles=sum(a['cycles']*COUNT[a['workload']] for a in group);macs=r*sum(COUNT[s]*k*n for s,(k,n) in SHAPES.items())
   weighted.append(dict(configuration=name,r=r,source=group[0]['source'],nominal_terms=group[0]['nominal_terms'],active_terms=group[0]['active_terms'],projections=196,cycles=cycles,logical_macs=macs,utilization_pct=100*macs/(group[0]['active_terms']*cycles)))
 writecsv(ROOT/'results/comparisons.csv',comparisons)
 writecsv(ROOT/'results/matched_parallelism.csv',[x for x in comparisons if x['nominal_matched_parallelism']])
 writecsv(ROOT/'results/weighted_196_projection_cycles.csv',weighted)
 writecsv(ROOT/'results/baseline_projection_cycles.csv',peers)
 return weighted

def report(new,weighted,failures):
 bottlenecks=[]
 for cfg in CONFIGS:
  mu,l,j=cfg;name=f'mu{mu}-L{l}-J{j}'
  for r in [1,4]:
   g=[x for x in new if x['configuration']==name and x['r']==r]
   if len(g)!=5:continue
   sums={k:sum(COUNT[x['workload']]*int(x[k]) for x in g) for k in ['cycles','core_cycles','reset_cycles','retire_cycles','readout_cycles','activation_port_bytes','key_port_bits']}
   bottlenecks.append(dict(configuration=name,r=r,**sums,nonretiring_core_cycles=sums['core_cycles']-sums['retire_cycles'],retirement_share_pct=100*sums['retire_cycles']/sums['cycles'],table_entries=l*(3**mu-1)//2,peak_activation_bytes=mu*l,peak_key_bits=l*j*(((3**mu-1)//2).bit_length()+1)))
 writecsv(ROOT/'results/bottleneck_summary.csv',bottlenecks)
 winners=[]
 for r in [1,4]:
  for terms in [16,32]:
   g=[x for x in weighted if (x['configuration'].startswith('mu') or x['configuration'].startswith('ku')) and x['r']==r and x['nominal_terms']==terms]
   best=min(x['cycles'] for x in g)
   winners.append(dict(r=r,terms=terms,best_cycles=best,tied_configurations=[x['configuration'] for x in g if x['cycles']==best]))
 save(ROOT/'results/recommendations.json',winners)
 lines=['# KU Leuven configuration sweep','',f'Accepted {len(new)}/50 Qwen-shaped projection cases; failures: {len(failures)}. Upstream arithmetic unchanged. No Vivado.','',
  '## Weighted 196-projection cycles','',
  '| Configuration | R | Terms nominal/active | Cycles | Computational utilization |','|---|---:|---:|---:|---:|']
 for w in weighted:lines.append(f"| {w['configuration']} | {w['r']} | {w['nominal_terms']}/{w['active_terms']} | {w['cycles']:,} | {w['utilization_pct']:.3f}% |")
 lines+=['','## Objective selection for subsequent hardware evaluation','',
  'Rank all verified KU configurations, including archived baselines, by minimum weighted cycles within each 16/32-term class and R. Preserve all exact ties; no selection based on LUMIXED advantage. These are native cycles, not measured throughput at achieved clock frequency.']
 for w in winners:lines.append(f"- R={w['r']}, {w['terms']} terms: {', '.join(w['tied_configurations'])}, {w['best_cycles']:,} cycles.")
 lines+=['','Recommend evaluating the full cycle-optimal tie set, including existing baselines. If resources limit the later Vivado campaign, use LUT table-entry counts and feeder bit widths as explicit structural tie-break candidates, not as measured area or timing. mu4 stores 40 combinations per table versus 4 for mu2; increasing mu does not automatically improve matched-term cycle performance.','',
  '## Numerical and adapter validation','',
  'The feeder uses unchanged counter/start/done/readout scheduling, with mu-dependent activation strides, seven-bit mu4 keys and four-bit mu2 keys. Keys follow pinned upstream MatmulUtil: radix-three digits (1-w), mirrored around 4/40, plus sign bit. Full decode round-trip and exact scalar dot checks cover every 9/81 key pattern. Separate HDL tests exercise exhaustive patterns, signed INT8 extremes, zeros and odd-K/partial-column tails. Four mu2 KV cross-checks require identical complete baseline timing/traffic counters and output hashes. No arithmetic RTL changes or hand-patched generated RTL.','',
  'All accepted outputs match the independent exact int64 matrix product bit-for-bit as INT32. Full outputs, inputs, keys, generated RTL, logs and executable hashes remain local. Per-case input/weight/reference/output hashes match archived peers. Tolerances are fixed at zero.','',
  '## Bottlenecks and comparison limits','',
  'Core cycles include registered LUT startup/drain; retirement cycles identify enabled column-group updates. Total includes per-row/per-column-tile reset and explicit one-word-per-cycle output collection. `bottleneck_summary.csv` separates reset, nonretiring core and readout cycles; presents activation/key traffic and structural LUT counts. The model uses resident inputs; it measures no external-memory DMA stalls for KU. Native interface comparisons retain the established boundary limitations in the parent benchmark. Equal nominal parallelism is separately reported from effective R=1 LUMIXED activity (8 active lanes in the old multi-row configurations). No measured hardware PPA claims.','',
  'Only mu/L/J and benchmark-only packing change for KU; physical output tile32, dependencies and operands are preserved. No new LUMIXED simulations, performance tuning or upstream arithmetic changes. Failed attempts are retained in failures.json and excluded from speedup claims; successful publication requires all source-supported cases and adapter checks to validate.']
 if failures:lines+=['','## Failures','',json.dumps(failures,indent=2)]
 (ROOT/'REPORT.md').write_text('\n'.join(lines)+'\n')
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 plt.rcParams.update({'font.family':'DejaVu Serif','font.size':8,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
 fig,axes=plt.subplots(1,2,figsize=(10,3.8),layout='constrained')
 for ax,r in zip(axes,[1,4]):
  g=[x for x in weighted if x['r']==r];g.sort(key=lambda x:x['cycles'])
  ax.barh([x['configuration'] for x in g],[x['cycles']/1e6 for x in g],color=['#2878b5' if x['configuration'].startswith(('ku','mu')) else '#e07b39' for x in g]);ax.invert_yaxis();ax.set_title(f'R={r}');ax.set_xlabel('196-projection resident cycles (million)')
 (ROOT/'figures').mkdir(exist_ok=True)
 for ext in ['png','svg','pdf']:
  path=ROOT/f'figures/weighted_cycles.{ext}';fig.savefig(path,dpi=300)
  if ext=='svg':path.write_text('\n'.join(s.rstrip() for s in path.read_text().splitlines())+'\n')
 plt.close(fig)

SHAPES={'Q':(1024,2048),'KV':(1024,1024),'O':(2048,1024),'GateUp':(1024,3072),'Down':(3072,1024)}
def publish(prov):
 assert len(COMPLETED)==50
 assert capture(['git','-C',UP,'status','--porcelain'])==''
 assert capture(['git','-C',UP/'chisel-float','status','--porcelain'])==''
 assert {p.name:sha(p) for p in (REPO/'src/main/scala').glob('*.scala')}==prov['production_lumixed_sha256']
 for path,h in prov['baseline_results_sha256'].items():assert sha(REPO/path)==h
 current=rows(ROOT/'results/projection_cycles.csv');assert len(current)==50 and all(x['status']=='PASS' and int(x['bit_mismatches'])==0 for x in current)
 assert len({(x['configuration'],x['workload'],x['r']) for x in current})==50
 assert load(ROOT/'results/adapter_validation.json')['mu2_baseline_cycle_crosschecks']==4
 evidence=[]
 for sub in ['cases','fixtures','rtl','logs','attempts']:
  for p in sorted((OUT/sub).rglob('*')):
   if p.is_file():evidence.append({'path':str(p.relative_to(OUT)),'bytes':p.stat().st_size,'sha256':sha(p)})
 save(ROOT/'raw_evidence_index.json',{'local_root':str(OUT),'files':evidence,'compiled_objects_published':False})
 public=[p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
 assert sum(p.stat().st_size for p in public)<20*1024**2
 for p in public:
  assert p.stat().st_size<20*1024**2
  if p.suffix not in ['.png','.pdf']:
   txt=p.read_text(errors='replace');assert not re.search(r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{40,}|ghp_[A-Za-z0-9]{30,}',txt),p
 save(ROOT/'PUBLICATION_REVIEW.json',{'accepted_projection_cases':50,'bit_mismatches':0,'adapter_checks':load(ROOT/'results/adapter_validation.json'),'production_RTL_unchanged':True,'upstream_RTL_unchanged':True,'baseline_evidence_unchanged':True,'raw_artifacts_local':True,'compact_bytes_before_review':sum(p.stat().st_size for p in public),'Vivado':False})
 before=git('ls-remote','--heads','origin','refs/heads/main')
 changes=git('status','--porcelain','--untracked-files=all').splitlines()
 assert all(x[3:].replace('"','').startswith(PREFIX) for x in changes),changes
 git('add','--',PREFIX)
 git('diff','--cached','--check')
 staged=git('diff','--cached','--name-only').splitlines();assert staged and all(x.startswith(PREFIX) for x in staged)
 git('-c','user.name=Kostis Ioannou','-c','user.email=132226067+IoannouKon@users.noreply.github.com','-c','commit.gpgsign=false','commit','-m','research: evaluate KU Leuven ternary LUT configurations')
 commit=git('rev-parse','HEAD')
 git('-c','push.followTags=false','push','-u','origin','refs/heads/research/ku-leuven-configuration-sweep:refs/heads/research/ku-leuven-configuration-sweep')
 remote=git('ls-remote','--heads','origin','refs/heads/research/ku-leuven-configuration-sweep').split()[0]
 assert remote==commit and git('ls-remote','--heads','origin','refs/heads/main')==before
 assert git('status','--porcelain')==''
 save(OUT/'publication.json',{'commit':commit,'remote_verified':True,'url':f'https://github.com/IoannouKon/LUMIXED/tree/research/ku-leuven-configuration-sweep/{PREFIX}','compact_only':True})
 return commit

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 lock=(OUT/'sweep.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 # If a successful publication exists, avoid rebuilding and recommitting it on resume.
 if (OUT/'publication.json').exists():
  p=load(OUT/'publication.json');assert git('ls-remote','--heads','origin','refs/heads/research/ku-leuven-configuration-sweep').split()[0]==p['commit'];return
 status('PREFLIGHT');prov=preflight();encoding_test();upstream()
 bench=module(BASE/'tools/benchmark.py')
 status('ADAPTER_VALIDATION');adapter_checks(bench)
 failures=[]
 for cfg in CONFIGS:
  mu,l,j=cfg
  try:
   status('ELABORATING',configuration=f'mu{mu}-L{l}-J{j}')
   elaborate(cfg,[(k,32) for k in [1024,2048,3072]])
   for shape,(k,n) in SHAPES.items():
    for r in [1,4]:
     try:
      status('SIMULATING',configuration=f'mu{mu}-L{l}-J{j}',workload=shape,r=r)
      row=execute(bench,cfg,shape,r,k,n);COMPLETED.append(row)
      writecsv(ROOT/'results/projection_cycles.csv',COMPLETED);status('RUNNING')
     except Exception:
      failures.append({'configuration':cfg,'workload':shape,'r':r,'trace':traceback.format_exc()});save(ROOT/'results/failures.json',failures)
  except Exception:
   failures.append({'configuration':cfg,'phase':'elaboration','trace':traceback.format_exc()});save(ROOT/'results/failures.json',failures)
 status('ANALYZING');save(ROOT/'results/failures.json',failures)
 weighted=baseline_comparisons(COMPLETED);report(COMPLETED,weighted,failures)
 save(ROOT/'results/validation.json',{'expected_cases':50,'completed_cases':len(COMPLETED),'failures':failures,'bit_mismatches':sum(x['bit_mismatches'] for x in COMPLETED),'acceptance':'zero full-output bit mismatches; exact int64 reference; immutable logical input/weight hashes'})
 assert not failures and len(COMPLETED)==50,'Incomplete or failed cases; preserved evidence; publication withheld'
 status('PUBLISHING');commit=publish(prov);status('COMPLETE',commit=commit,failures=0,published=True)

if __name__=='__main__':
 try:main()
 except Exception:
  failure=traceback.format_exc();print(failure,flush=True)
  save(ROOT/'results/workflow_failure.json',{'trace':failure,'completed':len(COMPLETED),'publication_withheld':True})
  status('FAILED',error='See sweep.log; partial evidence retained; resume skips valid cases')
  sys.exit(1)
