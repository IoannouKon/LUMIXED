#!/usr/bin/env python3
"""Prepare private, pinned publication replay. Never writes the source checkout."""
import signal,argparse,hashlib,json,os,pathlib,shutil,subprocess,sys,zipfile,time
ROOT=pathlib.Path(os.environ.get('LUMIXED_MIXED_ROOT','/var/tmp/lumixed-gemmini-mixed-20261202'))
CY=ROOT/'chipyard'; L=ROOT/'lumixed'; E=L/'verification/GEMMINI_MIXED_PRECISION_EVALUATION'; RAW=ROOT/'raw'; CACHE=ROOT/'cache'
ORIGINAL=pathlib.Path('/home/kioannou/chipyard_1.15.0'); TOOLS=pathlib.Path('/home/kioannou/chipyard_1.13.0/.conda-env')
FROZEN='13c701bce0dc2e45fd0dba9877b65ab35b2beae8'
REFS={'rounded-accuracy-publication':'3070f34481f0bc792a62cdf9cbdd71f9bfcd91bd','publication-cycle-validation':'37476491457ee409fb7570ccdb93e7064c2d088b','sota-lut-accelerators':'53521caca82ebaf83cf8df5c724cd1f83dbacea0','ku-leuven-matched-benchmark':'2b59d00abfb51576396cd8d90342f7f7d4d521ea','id16-publication-evaluation':'a13be828774a817b403499b886a669a2a729bc31'}
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
def save(p,v):
 p=pathlib.Path(p);p.parent.mkdir(parents=True,exist_ok=True); t=p.with_name(p.name+'.tmp');t.write_text(json.dumps(v,indent=2)+'\n');os.replace(t,p)
def cmd(a,log,cwd=None,env=None,timeout=7200):
 log=pathlib.Path(log);log.parent.mkdir(parents=True,exist_ok=True);save(log.with_suffix('.command.json'),list(map(str,a)))
 with log.open('wb') as f:
  r=subprocess.Popen(list(map(str,a)),cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  try:r.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
   os.killpg(r.pid,signal.SIGTERM)
   try:r.wait(timeout=15)
   except subprocess.TimeoutExpired:os.killpg(r.pid,signal.SIGKILL);r.wait()
   save(log.with_suffix('.exit.json'),dict(timeout=True,returncode=r.returncode));raise
 save(log.with_suffix('.exit.json'),dict(timeout=False,returncode=r.returncode))
 if r.returncode:raise RuntimeError(f'exit {r.returncode}: {log}')
def output(a,cwd=None):return subprocess.check_output(list(map(str,a)),cwd=cwd,text=True).strip()
def env():
 e=os.environ.copy(); e.pop('USE_CHISEL7',None)
 for p in ['tmp','home','xdg','coursier']:(CACHE/p).mkdir(parents=True,exist_ok=True)
 e.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PATH=f'{TOOLS}/bin:{TOOLS}/riscv-tools/bin:/home/kioannou/.local/opt/firtool-1.75.0/bin:'+e.get('PATH',''),LD_LIBRARY_PATH=f'{TOOLS}/lib:{TOOLS}/riscv-tools/lib',RISCV=str(TOOLS/'riscv-tools'),HOME=str(CACHE/'home'),TMPDIR=str(CACHE/'tmp'),TMP=str(CACHE/'tmp'),TEMP=str(CACHE/'tmp'),XDG_CACHE_HOME=str(CACHE/'xdg'),COURSIER_CACHE=str(CACHE/'coursier'),PYTHONDONTWRITEBYTECODE='1',JAVA_TOOL_OPTIONS=f'-Xmx6G -Xss8M -XX:ActiveProcessorCount=2 -Djava.io.tmpdir={CACHE}/tmp -Duser.home={CACHE}/home',CXX=str(TOOLS/'bin/x86_64-conda-linux-gnu-g++'),CC=str(TOOLS/'bin/x86_64-conda-linux-gnu-gcc'),MAKEFLAGS='-j2',MPLCONFIGDIR=str(CACHE/'matplotlib'))
 return e
def snapshot():
 d={}
 for name,a,cwd in [('status',['git','status','--porcelain=v1','-b'],ORIGINAL),('staged',['git','diff','--cached','--binary'],ORIGINAL),('unstaged',['git','diff','--binary'],ORIGINAL),('gemmini',['git','diff','--binary'],ORIGINAL/'generators/gemmini')]:
  b=subprocess.check_output(a,cwd=cwd);d[name]=hashlib.sha256(b).hexdigest()
 d['untracked']={}
 for base in [ORIGINAL,ORIGINAL/'generators/gemmini']:
  for s in subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=base).split(b'\0'):
   if s:
    p=base/os.fsdecode(s)
    if p.is_file():d['untracked'][str(p)]=sha(p)
 return d

BASE=pathlib.Path("/var/tmp/lumixed-jsa-finalization-20261201")
PYTHON=str(TOOLS/"bin/python")
