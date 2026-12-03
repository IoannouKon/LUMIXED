import os,sys,json,hashlib,pathlib,subprocess,shutil,time,zipfile,signal
sys.dont_write_bytecode=True
R=pathlib.Path(os.environ.get('LUMIXED_RELEASE_ROOT','/var/tmp/lumixed-v1-release-20261203'));E=pathlib.Path(__file__).resolve().parent;L=E.parents[1];C=R/'cache';CY=R/'chipyard';T=pathlib.Path('/home/kioannou/chipyard_1.13.0/.conda-env');FROZEN='13c701bce0dc2e45fd0dba9877b65ab35b2beae8'
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
def save(p,x):
 p=pathlib.Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2)+'\n')
def env():
 e=os.environ.copy();e.pop('USE_CHISEL7',None)
 for x in ['home','tmp','xdg','coursier']:(C/x).mkdir(exist_ok=True)
 e.update(HOME=str(C/'home'),TMPDIR=str(C/'tmp'),TMP=str(C/'tmp'),TEMP=str(C/'tmp'),XDG_CACHE_HOME=str(C/'xdg'),COURSIER_CACHE=str(C/'coursier'),RISCV=str(T/'riscv-tools'),LD_LIBRARY_PATH=f'{T}/lib:{T}/riscv-tools/lib',PATH=f'/home/kioannou/.local/opt/firtool-1.75.0/bin:{T}/bin:{T}/riscv-tools/bin:'+e['PATH'],JAVA_TOOL_OPTIONS=f'-Xmx4G -Xss8M -XX:ActiveProcessorCount=2 -Djava.io.tmpdir={C}/tmp -Duser.home={C}/home',CXX=str(T/'bin/x86_64-conda-linux-gnu-g++'),CC=str(T/'bin/x86_64-conda-linux-gnu-gcc'),MAKEFLAGS='-j2',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0')
 return e

def run(a,log,cwd=R,expected=0,timeout=2400,extra=None):
 log=pathlib.Path(log);log.parent.mkdir(parents=True,exist_ok=True)
 save(log.with_suffix('.command.json'),dict(argv=list(map(str,a)),cwd=str(cwd),timeout=timeout));ee=env();ee.update(extra or {})
 with log.open('wb') as f:
  p=subprocess.Popen(list(map(str,a)),cwd=cwd,env=ee,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  try:p.wait(timeout=timeout)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait();raise RuntimeError('TIMEOUT '+str(log))
 save(log.with_suffix('.exit.json'),dict(returncode=p.returncode))
 if expected is not None and p.returncode!=expected:raise RuntimeError(f'exit {p.returncode}: {log}\n'+log.read_text(errors='replace')[-2500:])
 return p.returncode

def compiler(src,out):
 out.mkdir(parents=True,exist_ok=True);tc=C/'toolchain'
 run([T/'bin/java','-cp',':'.join(str(tc/f'scala-{n}-2.13.16.jar') for n in ['compiler','library','reflect']),'scala.tools.nsc.Main','-classpath',tc/'publication-generator.jar',f'-Xplugin:{tc}/chisel-plugin_2.13.16-6.7.0.jar','-d',out,*src],out.parent/'compile.log')
def overlay(cls,target):
 repl={str(p.relative_to(cls)):p for p in cls.rglob('*.class')}
 with zipfile.ZipFile(C/'toolchain/publication-generator.jar') as z,zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
  for i in z.infolist():
   if i.filename not in repl:out.writestr(i,z.read(i))
  for name,p in repl.items():out.write(p,name)
