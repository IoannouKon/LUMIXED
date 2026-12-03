import sys
sys.dont_write_bytecode=True
from common import *
import fcntl
def status(phase,**kw):save(E/'status.json',dict(phase=phase,pid=os.getpid(),timestamp=time.time(),**kw))
def pinned_sources():
 d=json.loads((E/'dependency_manifest.json').read_text())
 assert all(sha(ROOT/p)==v for p,v in d['sources'].items())
 assert snapshot()==json.loads((ROOT/'original-preservation.json').read_text())
 return d
def compile_jar():
 dep=pinned_sources(); tc=CACHE/'toolchain'; target=tc/'publication-generator.jar';complete=tc/'generator_complete.json'
 key=hashlib.sha256(json.dumps(dep,sort_keys=True).encode()).hexdigest()
 if complete.exists() and target.exists():
  old=json.loads(complete.read_text())
  if old['key']==key and old['sha256']==sha(target):return target
 cls=CACHE/'classes';cls.mkdir(exist_ok=True)
 jars=[tc/f'scala-{n}-2.13.16.jar' for n in ['compiler','library','reflect']]
 src=[*sorted((CY/'generators/gemmini/src/main/scala/gemmini').glob('*.scala')),*sorted((CY/'generators/LUMIXED/src/main/scala').glob('*.scala')),CY/'generators/chipyard/src/main/scala/config/GemminiEditedConfigs.scala',E/'MixedPrecisionConfigs.scala']
 cmd([TOOLS/'bin/java','-cp',':'.join(map(str,jars)),'scala.tools.nsc.Main','-classpath',tc/'chipyard.jar',f'-Xplugin:{tc}/chisel-plugin_2.13.16-6.7.0.jar','-d',cls,*src],ROOT/'logs/compile-generator.log',ROOT,env())
 out=target.with_suffix('.next.jar')
 classes={str(p.relative_to(cls)):p for p in cls.rglob('*.class')}
 with zipfile.ZipFile(tc/'chipyard.jar') as source,zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as dest:
  for item in source.infolist():
   if item.filename.startswith(('gemmini/','LUMIXED_PACKAGE/')) or item.filename in classes:continue
   dest.writestr(item,source.read(item))
  for name,p in classes.items():dest.write(p,name)
 os.replace(out,target);save(complete,dict(key=key,sha256=sha(target),compiled_classes=len(classes),source_hashes={str(p.relative_to(ROOT)):sha(p) for p in src}))
 return target

def _build(c,rtl_only=False):
 jar=compile_jar();folder=CACHE/'build'/c['configuration'];folder.mkdir(parents=True,exist_ok=True)
 sim=folder/'simulator';key=dict(jar_sha256=sha(jar),config=c,verilator_sha256=sha(TOOLS/'bin/verilator'),makefile_sha256=sha(CY/'sims/verilator/Makefile'),traffic_sha256=sha(E/'Traffic.sv'))
 complete=folder/'complete.json'
 if complete.exists() and sim.exists():
  prev=json.loads(complete.read_text())
  if prev['key']==key and prev['simulator_sha256']==sha(sim):return sim
 status('BUILD',configuration=c['configuration'])
 args=[TOOLS/'bin/make','-f',CY/'sims/verilator/Makefile','-j2',f'base_dir={CY}',f'sim_dir={folder}',f'sim={sim}',f'CONFIG={c["config_class"]}','CONFIG_PACKAGE=chipyard',f'GENERATOR_CLASSPATH={jar}',f'TAPEOUT_CLASSPATH={CACHE}/toolchain/tapeout.jar','SBT=/bin/false','CHIPYARD_SCALA_SOURCES=','CHIPYARD_VLOG_SOURCES=','TAPEOUT_SCALA_SOURCES=','TAPEOUT_VLOG_SOURCES=','SCALA_BUILDTOOL_DEPS=','SBT_SOURCES=',f'JAVA_TMP_DIR={CACHE}/tmp','NUMACTL=0',f'EXTRA_SIM_SOURCES={E}/Traffic.sv','-o',str(CACHE/'toolchain/tapeout.jar')]
 if rtl_only:args.append('verilog')
 cmd(args,folder/('elaborate.log' if rtl_only else 'build.log'),folder,env(),14400)
 if rtl_only:return next(folder.glob('generated-src/*/gen-collateral'))
 assert sim.exists(); save(complete,dict(key=key,simulator_sha256=sha(sim),files={str(p.relative_to(folder)):sha(p) for p in folder.glob('generated-src/**/Gemmini.sv')},memory_model='SimDRAM mm_magic, no +dramsim; default Chipyard RocketConfig'))
 return sim

def build(c,rtl_only=False):
 lock=(CACHE/'build.lock').open('a')
 with lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  return _build(c,rtl_only)

if __name__=='__main__':
 os.sched_setaffinity(0,{6,18});os.nice(10)
 c=next(c for c in json.loads((E/'configuration_manifest.json').read_text()) if c['configuration']==sys.argv[1])
 print(build(c),flush=True)
