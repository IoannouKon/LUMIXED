#!/usr/bin/env python3
import sys
sys.dont_write_bytecode=True
from common import *
from build import build,status,pinned_sources
from execute import execute
from units import mac_test,bank_test
from hardware import w8_compatible,prepare,execute as implement,wait_slot
from data import SHAPES,fixture
from report import summarize
import fcntl,traceback

def progress(phase,**kw):
 save(E/'status.json',dict(phase=phase,pid=os.getpid(),timestamp=time.time(),**kw))
 successes={};failures={}
 for typ in ['smoke','cases','hardware']:
  for p in (RAW/typ).glob('*/**/result.json'):
   r=json.loads(p.read_text());name=str(p.relative_to(RAW))
   if r.get('result')=='PASS' or r.get('routed'):successes[name]=r
   elif typ!='hardware' or r.get('exit_code',0)!=0:failures[name]=r
 save(E/'completed_cases.json',successes);save(E/'failed_cases.json',failures)

def gen_for(c):return next((CACHE/'build'/c['configuration']).glob('generated-src/*/gen-collateral'))
def config_w8():
 old=json.loads((BASE/'lumixed/verification/GEMMINI_PUBLICATION_VALIDATION/configurations.json').read_text())
 return [dict(c,ids=c['ids_per_read_write_pool']) for c in old]

def license_probe():
 wait_slot();d=RAW/'hardware/license_probe';d.mkdir(parents=True,exist_ok=True)
 if (d/'PASS.json').exists():return
 (d/'probe.sv').write_text('module LicenseProbe(input clock,input [7:0]d,output reg [7:0]q);always @(posedge clock)q<=d;endmodule\n')
 (d/'probe.tcl').write_text('set_param general.maxThreads 2\nif {[version -short] ne "2023.2"} {error "Wrong Vivado version"}\nif {[llength [get_parts xcu250-figd2104-2-e]]!=1} {error "U250 unavailable"}\nread_verilog probe.sv\nsynth_design -top LicenseProbe -part xcu250-figd2104-2-e\nreport_utilization -file utilization.rpt\nputs "LICENSE_SYNTH_PASS"\nexit\n')
 ve=env();ve.pop('LD_LIBRARY_PATH',None);ve['PATH']='/tools/Xilinx/Vivado/2023.2/bin:'+os.environ['PATH'];ve['XILINX_VIVADO']='/tools/Xilinx/Vivado/2023.2'
 cmd(['/tools/Xilinx/Vivado/2023.2/bin/vivado','-mode','batch','-nojournal','-source','probe.tcl'],d/'probe.log',d,ve,600)
 assert 'LICENSE_SYNTH_PASS' in (d/'probe.log').read_text();save(d/'PASS.json',dict(result='PASS',part='xcu250-figd2104-2-e',version='2023.2',probe_sha256=sha(d/'probe.tcl')))

def publish():
 v=json.loads((E/'validation.json').read_text());assert v['status']=='COMPLETE',v
 assert output(['git','branch','--show-current'],L)=='research/gemmini-mixed-precision-evaluation'
 assert output(['git','rev-parse','HEAD:src/main/scala'],L)==output(['git','rev-parse',FROZEN+':src/main/scala'],L)
 assert snapshot()==json.loads((ROOT/'original-preservation.json').read_text())
 # Only compact evidence and source snapshots are staged, never caches/raw binaries.
 manifest={str(p.relative_to(E)):sha(p) for p in E.rglob('*') if p.is_file() and p.name not in ['publication.json','status.json','compact_checksums.json'] and '__pycache__' not in p.parts}
 save(E/'compact_checksums.json',manifest)
 for p in E.rglob('*'):
  if p.is_file():assert p.stat().st_size<100*2**20,f'Unexpected non-compact file {p}'
 cmd(['git','add','--','verification/GEMMINI_MIXED_PRECISION_EVALUATION'],ROOT/'logs/git-add.log',L)
 staged=output(['git','diff','--cached','--name-only'],L).splitlines();assert all(s.startswith('verification/GEMMINI_MIXED_PRECISION_EVALUATION/') for s in staged)
 if staged:cmd(['git','-c','user.name=IoannouKon','-c','user.email=132226067+IoannouKon@users.noreply.github.com','commit','-m','Evaluate precision-specialized FP32 Gemmini W4/W2 against LUMIXED'],ROOT/'logs/git-commit.log',L)
 commit=output(['git','rev-parse','HEAD'],L)
 cmd(['git','push','origin','HEAD:refs/heads/research/gemmini-mixed-precision-evaluation'],ROOT/'logs/git-push.log',L,timeout=600)
 assert output(['git','ls-remote','origin','refs/heads/research/gemmini-mixed-precision-evaluation'],L).split()[0]==commit
 check=ROOT/('published-verification-'+commit[:12]);cmd(['git','clone','--single-branch','--branch','research/gemmini-mixed-precision-evaluation','--no-hardlinks','git@github.com:IoannouKon/LUMIXED.git',check],ROOT/'logs/git-fresh-clone.log',ROOT,timeout=600)
 assert output(['git','rev-parse','HEAD'],check)==commit
 fresh=check/'verification/GEMMINI_MIXED_PRECISION_EVALUATION'
 assert all(sha(fresh/p)==h for p,h in manifest.items());save(E/'publication.json',dict(commit=commit,branch='research/gemmini-mixed-precision-evaluation',fresh_checkout_verified=True,files=len(manifest)))

def main():
 os.sched_setaffinity(0,{6,18});os.nice(10)
 lock=(ROOT/'pipeline.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 save(E/'worker.json',dict(pid=os.getpid(),cpu_affinity=sorted(os.sched_getaffinity(0)),build_workers=2,vivado_threads=2,main_log=str(ROOT/'logs/workflow.log')))
 configs=json.loads((E/'configuration_manifest.json').read_text());errors=[];valid=[]
 pinned_sources()
 # Preserve W8 code and generated hardware before reusing earlier measurements.
 cmd([PYTHON,'-B',E/'test_packing.py'],ROOT/'logs/packing-validation.log',ROOT,env())
 progress('W8_COMPATIBILITY');reuse={}
 for c in config_w8():
  try:
   build(c,rtl_only=True);gen=gen_for(c);ok=w8_compatible(c,gen)
   proof=json.loads((E/'w8_compatibility'/f'{c["configuration"]}.json').read_text())
   reuse[c['configuration']]=dict(compatible=ok,core_compatible=proof['core_compatible'],environment_compatible=proof['environment_compatible'],commit='92490c3bb43d6e4f1b830740bd5a4f73ceff13c9',ppa_commit='41f9ca366700c0a336aa4e756e9b21130667910c')
   if not proof['core_compatible']:raise RuntimeError('W8 emitted core closure changed; refuse historical reuse; source investigation required')
   if not ok:
    # A changed Rocket environment requires actual W8 reruns instead of mixing old cycles.
    progress('W8_REQUIRED_REGRESSION',configuration=c['configuration']);sim=build(c)
    for name,k,n in [('fp32_precision',1,256),('partial_tail',33,7),('multi_k_chunk',257,65)]:
     r=execute(c,sim,name,k,n,0,True);assert r['result']=='PASS',r.get('error')
    for name,k,n,calls in SHAPES:
     r=execute(c,sim,name,k,n,calls);assert r['result']=='PASS',r.get('error')
   if c['array']==4 and c['ids']==8:mac_test(dict(c,weight_bits=8),gen)
   for name,k,n,calls in SHAPES:
    f=fixture(8,name,k,n);old=json.loads((BASE/'raw/cases'/c['configuration']/name/'result.json').read_text())
    assert old['input_sha256']==sha(f/'x.bin') and old['weight_row_major_sha256']==sha(f/'w.bin')
    assert old['result']=='PASS' and old['arithmetic_mismatches']==0
  except Exception as ex:
   reuse[c['configuration']]=dict(compatible=False,error=str(ex))
   errors.append(dict(stage='W8_COMPATIBILITY',config=c,error=str(ex),traceback=traceback.format_exc()))
 save(E/'w8_reuse.json',reuse)
 # Every configuration must pass partial/unaligned/forwarding smokes before full GEMMs.
 for c in configs:
  try:
   progress('FUNCTIONAL_GATES',configuration=c['configuration']);sim=build(c);gen=gen_for(c)
   mac_test(c,gen)
   if c['array']==4 and c['ids']==8:bank_test(c,gen)
   for name,k,n in [('fp32_precision',1,1<<c['weight_bits']),('partial_tail',33,7),('multi_k_chunk',257,65)]:
    r=execute(c,sim,name,k,n,0,True);assert r['result']=='PASS',r.get('error')
   valid.append((c,sim))
  except Exception as ex:errors.append(dict(stage='FUNCTIONAL_GATES',configuration=c['configuration'],error=str(ex),traceback=traceback.format_exc()))
  save(E/'workflow_failures.json',errors)
 for c,sim in valid:
  for name,k,n,calls in SHAPES:
   progress('PRIMARY_SIMULATIONS',configuration=c['configuration'],projection=name)
   try:
    r=execute(c,sim,name,k,n,calls);assert r['result']=='PASS',r.get('error')
   except Exception as ex:errors.append(dict(stage='PRIMARY',configuration=c['configuration'],projection=name,error=str(ex)))
   save(E/'workflow_failures.json',errors)
 # Never consume a design with incomplete or failed full numerical validation.
 progress('HARDWARE_PREFLIGHT');license_probe();handoff={}
 for c,sim in valid:
  try:
   progress('RTL_HANDOFF',configuration=c['configuration']);bundle=prepare(c,gen_for(c));handoff[c['configuration']]=json.loads((bundle.parent/'manifest.json').read_text());save(E/'rtl_handoff_manifest.json',handoff)
   progress('VIVADO_IMPLEMENTATION',configuration=c['configuration']);r=implement(c,bundle)
   if not r['routed']:errors.append(dict(stage='VIVADO',configuration=c['configuration'],error='Implementation not routed',result=r))
  except Exception as ex:errors.append(dict(stage='VIVADO',configuration=c['configuration'],error=str(ex),traceback=traceback.format_exc()))
  save(E/'workflow_failures.json',errors)
  try:summarize()
  except Exception as ex:save(E/'report_failure.json',dict(error=str(ex),traceback=traceback.format_exc()))
 progress('FINALIZATION');v=summarize(package=True)
 if v['status']=='COMPLETE':
  progress('PUBLISHING');publish();progress('COMPLETE',publication=json.loads((E/'publication.json').read_text()),validation=v)
 else:progress('INCOMPLETE',validation=v,failures=len(errors))
if __name__=='__main__':
 try:main()
 except Exception as ex:
  save(E/'fatal_failure.json',dict(error=str(ex),traceback=traceback.format_exc()));progress('FAILED',error=str(ex));raise
