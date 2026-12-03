"""Frozen C1-C4 native-boundary flow, applied to validated low-bit RTL only."""
from common import *
import csv,re,importlib.util,fcntl,gzip
VIVADO='/tools/Xilinx/Vivado/2023.2/bin/vivado'
def modules(folder,top="Gemmini"):
 m={}
 for p in list(folder.glob('*.sv'))+list(folder.glob('*.v')):
  for block in re.finditer(r'(?ms)^\s*module\s+(\w+)\b.*?^\s*endmodule\b[^\n]*',p.read_text(errors='replace')):m[block[1]]=(p,block[0])
 used=set();todo=[top]
 while todo:
  n=todo.pop()
  if n in used:continue
  used.add(n);body=re.sub(r'/\*.*?\*/|//[^\n]*','',m[n][1],flags=re.S);todo.extend((set(re.findall(r'\b[A-Za-z_]\w*\b',body))&set(m))-used)
 return m,used

def normalize(t):
 t=re.sub(r'/\*.*?\*/|//[^\n]*','',t,flags=re.S)
 # Only diagnostic source locations, never datapath expressions.
 t=re.sub(r'(?:[\w./-]+/)?[\w.-]+\.scala:\d+(?::\d+)?','SOURCE.scala:LINE',t)
 return re.sub(r'\s+','',t)
def w8_compatible(c,gen):
 old=next((BASE/'cache/build'/c['configuration']).glob('generated-src/*/gen-collateral'))
 a,au=modules(old);b,bu=modules(gen);bad=[n for n in sorted(au|bu) if n not in a or n not in b or normalize(a[n][1])!=normalize(b[n][1])]
 ea,eu=modules(old,'TestHarness');eb,ev=modules(gen,'TestHarness')
 environment_bad=[n for n in sorted((eu|ev)-(au|bu)) if n not in ea or n not in eb or normalize(ea[n][1])!=normalize(eb[n][1])]
 row=dict(configuration=c['configuration'],compatible=not bad and not environment_bad,core_compatible=not bad,environment_compatible=not environment_bad,environment_different=environment_bad,old_modules=len(au),new_modules=len(bu),different=bad,scope='Module-body closure incl SRAM; source diagnostics normalized; not formal equivalence')
 save(E/'w8_compatibility'/f'{c["configuration"]}.json',row);return not bad and not environment_bad

def prepare(c,gen):
 full=[json.loads(p.read_text()) for p in (RAW/'cases'/c['configuration']).glob('*/result.json')];assert len(full)==5 and all(r['result']=='PASS' and r['bit_mismatches']==0 for r in full)
 comp=json.loads((CACHE/'build'/c['configuration']/'complete.json').read_text());assert all(r['key']['simulator_sha256']==comp['simulator_sha256'] for r in full)
 m,used=modules(gen);bundle=RAW/'hardware'/c['configuration']/'bundle';bundle.mkdir(parents=True,exist_ok=True)
 files=sorted({m[n][0] for n in used});hashes={}
 for p in files:
  target=bundle/p.name
  if target.exists():assert sha(target)==sha(p)
  else:shutil.copy2(p,target)
  hashes[p.name]=sha(target)
 spec=importlib.util.spec_from_file_location('native_boundary',E/'vivado/prepare_native.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 wrapper=mod.registered('Gemmini',mod.ports(m['Gemmini'][0].read_text(),'Gemmini'));(bundle/'RegisteredBoundary.sv').write_text(wrapper);(bundle/'timing.xdc').write_text('create_clock -name benchmark_clk -period 20 [get_ports clock]\n')
 cmd([TOOLS/'bin/verilator','--lint-only','--timing','--assert','-Wno-fatal','--top-module','RegisteredBoundary',*sorted(bundle.glob('*.v')),*sorted(bundle.glob('*.sv'))],bundle.parent/'lint.log',ROOT,env(),900)
 save(bundle.parent/'manifest.json',dict(config=c,files_sha256={p.name:sha(p) for p in bundle.iterdir() if p.is_file()},core_hashes=hashes,wrapper_sha256=sha(bundle/'RegisteredBoundary.sv'),simulator_sha256=comp['simulator_sha256'],generator_sha256=comp['key']['jar_sha256'],simulation_to_PPA_core_identity=True,reachable_modules=sorted(used),flow_sha256=sha(E/'vivado/implement.tcl'),part='xcu250-figd2104-2-e',period_ns=20,max_threads=2))
 return bundle

def wait_slot():
 # Automated queue, not interactive polling. Never interrupts another job.
 while True:
  busy=[]
  for p in pathlib.Path('/proc').glob('[0-9]*/cmdline'):
   try:
    if p.stat().st_uid!=os.getuid():continue
    s=p.read_bytes().replace(b'\0',b' ').decode(errors='ignore')
    if '/bin/unwrapped/lnx64.o/vivado' in s:busy.append(p.parent.name)
   except OSError:pass
  if not busy:return
  save(E/'status.json',dict(phase='WAIT_OTHER_VIVADO',pids=busy,pid=os.getpid()));time.sleep(60)

def utilization(p):
 d={};labels={'CLB LUTs':'luts','Slice LUTs':'luts','LUT as Logic':'logic_luts','LUT as Memory':'lut_memory','LUT as Distributed RAM':'lutram','LUT as Shift Register':'srl','Register as Flip Flop':'ffs','RAMB18':'bram18','RAMB36/FIFO':'bram36','URAM':'uram','DSPs':'dsps','DSP Slices':'dsps'}
 if not p.exists():return d
 for line in p.read_text(errors='replace').splitlines():
  x=[a.strip() for a in line.split('|')]
  if len(x)>2 and x[1].rstrip('*').strip() in labels:
   key=labels[x[1].rstrip('*').strip()]
   if key not in d:
    try:d[key]=float(x[2].replace(',',''))
    except ValueError:pass
 return d

def collect(c,out,rc,elapsed):
 r=dict(configuration=c['configuration'],array=c['array'],weight_bits=c['weight_bits'],DMA_ID=c['ids'],exit_code=rc,runtime_seconds=elapsed,part='xcu250-figd2104-2-e',period_ns=20,power_method='vectorless, not measured energy',stage='post_route' if (out/'route.dcp').exists() else 'synthesis' if (out/'synth.dcp').exists() else 'failed')
 for scope,f in [('core','utilization_core_post_route.rpt'),('wrapper','utilization_post_route.rpt'),('synth','synth_utilization.rpt')]:r.update({scope+'_'+k:v for k,v in utilization(out/f).items()})
 if (out/'metrics.tsv').exists():
  for line in (out/'metrics.tsv').read_text().splitlines()[1:]:
   x=line.split('\t')
   if len(x)==2:r[x[0]]=x[1]
 p=out/'power_post_route_vectorless.rpt'
 if p.exists():
  text=p.read_text()
  for name,k in [('Total On-Chip Power (W)','total_power_w'),('Dynamic (W)','dynamic_power_w'),('Device Static (W)','static_power_w')]:
   m=re.search(r'\|\s*'+re.escape(name)+r'\s*\|\s*([-+0-9.eE]+)',text)
   if m:r[k]=float(m[1])
 p=out/'timing_post_route.rpt'
 if p.exists():
  m=re.search(r'WNS\(ns\)\s+TNS\(ns\).*?WHS\(ns\)\s+THS\(ns\)[^\n]*\n[^\n]*\n\s*([^\n]+)',p.read_text(),re.S)
  if m:
   x=m[1].split()
   for k,i in [('wns_ns',0),('tns_ns',1),('whs_ns',4),('ths_ns',5)]:r[k]=float(x[i])
 r['routed']=r.get('route_complete')=='1';r['timing_pass']=r['routed'] and float(r.get('wns_ns',-1))>=0 and float(r.get('whs_ns',-1))>=0
 return r

def execute(c,bundle):
 d=bundle.parent;done=d/'result.json';manifest=sha(d/'manifest.json')
 if done.exists():
  old=json.loads(done.read_text())
  if old.get('input_manifest_sha256')==manifest and old.get('routed'):return old
 wait_slot();free=shutil.disk_usage(ROOT).free;assert free>30*2**30
 lock=(ROOT/'vivado.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX)
 out=d/f'implementation-{time.time_ns()}';start=time.monotonic();rc=0
 try:
  venv=env();venv.pop('LD_LIBRARY_PATH',None);venv['PATH']='/tools/Xilinx/Vivado/2023.2/bin:'+os.environ.get('PATH','');venv['XILINX_VIVADO']='/tools/Xilinx/Vivado/2023.2';venv['XILINX_LOCAL_USER_DATA']='no'
  cmd([VIVADO,'-mode','batch','-nojournal','-log',d/'vivado.log','-source',E/'vivado/implement.tcl','-tclargs',bundle,out],d/'console.log',d,venv,21600)
 except Exception as ex:rc=1;save(d/'failure.json',dict(error=str(ex),preserved_output=str(out)))
 r=collect(c,out,rc,time.monotonic()-start);r['input_manifest_sha256']=manifest;save(done,r)
 dest=E/'reports'/c['configuration'];dest.mkdir(parents=True,exist_ok=True)
 for p in out.glob('*'):
  if p.suffix in ['.rpt','.tsv','.xdc']:
   if p.stat().st_size<10*2**20:shutil.copy2(p,dest/p.name)
   else:
    with p.open('rb') as f,gzip.open(dest/(p.name+'.gz'),'wb') as g:shutil.copyfileobj(f,g)
 save(dest/'result.json',r)
 save(dest/'local_artifacts.json',{str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in d.rglob('*') if p.is_file()})
 return r
