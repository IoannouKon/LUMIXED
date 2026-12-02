#!/usr/bin/env python3
"""Prepare private, pinned publication replay. Never writes the source checkout."""
import signal,argparse,hashlib,json,os,pathlib,shutil,subprocess,sys,zipfile,time
ROOT=pathlib.Path(os.environ.get('LUMIXED_JSA_ROOT','/var/tmp/lumixed-jsa-finalization-20261201'))
CY=ROOT/'chipyard'; L=ROOT/'lumixed'; E=L/'verification/GEMMINI_PUBLICATION_VALIDATION'; RAW=ROOT/'raw'; CACHE=ROOT/'cache'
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

def main():
 E.mkdir(parents=True,exist_ok=True);RAW.mkdir(exist_ok=True)
 before=snapshot();sp=ROOT/'original-preservation.json'
 if sp.exists():assert before==json.loads(sp.read_text()),'Original checkout changed externally; review before proceeding'
 else:save(sp,before)
 subprocess.run(['git','merge-base','--is-ancestor',FROZEN,'HEAD'],cwd=L,check=True)
 subprocess.run(['git','diff','--exit-code',FROZEN,'--','src','Gemmini_Edited'],cwd=L,check=True,stdout=subprocess.DEVNULL)
 # Evidence commits may advance this research branch; production source bytes remain frozen.
 assert output(['git','branch','--show-current'],L)=='research/gemmini-publication-validation'
 # Independent worktrees of the research clone, never merges into production.
 for name,rev in REFS.items():
  assert output(['git','rev-parse','origin/research/'+name],L)==rev,(name,'remote revision drift')
  dst=ROOT/'research'/name
  if not dst.exists():cmd(['git','worktree','add','--detach',dst,rev],ROOT/f'logs/research-{name}.log',L)
 # Clone initialized submodule objects/sources independently; never share writable files.
 for line in output(['git','ls-tree','-r','HEAD'],CY).splitlines():
  if not line.startswith('160000 '):continue
  left,p=line.split('\t');rev=left.split()[2];src=ORIGINAL/p;dst=CY/p
  if not (src/'.git').exists():continue
  if not (dst/'.git').exists():
   cmd(['git','clone','--no-hardlinks','--no-checkout',src,dst],ROOT/('logs/submodule-'+p.replace('/','_')+'.log'))
   cmd(['git','checkout','--detach',rev],ROOT/('logs/checkout-'+p.replace('/','_')+'.log'),dst)
 # Restore frozen LUMIXED source bytes, plus archived edited Gemmini source bytes.
 for src in (L/'src/main/scala').glob('*.scala'):shutil.copy2(src,CY/'generators/LUMIXED/src/main/scala'/src.name)
 gp=CY/'generators/gemmini'
 assert output(['git','rev-parse','HEAD'],gp)=='8c3f9923a44a2fe2c7930587be297d6d4f8c09ca'
 for src in (L/'Gemmini_Edited/src/main/scala/gemmini').glob('*.scala'):shutil.copy2(src,gp/'src/main/scala/gemmini'/src.name)
 shutil.copy2(L/'Gemmini_Edited/chipyard/GemminiEditedConfigs.scala',CY/'generators/chipyard/src/main/scala/config/GemminiEditedConfigs.scala')
 dep=json.loads((ROOT/'research/id16-publication-evaluation/verification/ID16_PUBLICATION_EVALUATION/source_provenance.json').read_text())
 hashes={};tc=CACHE/'toolchain';tc.mkdir(exist_ok=True)
 for name,key in [('chipyard.jar','base_chipyard_jar_sha256'),('tapeout.jar','tapeout_jar_sha256')]:
  source=pathlib.Path('/var/tmp/lumixed-rounded-scaling.3q0lokdm/evidence/toolchain')/name
  expected=dep['baseline_dependencies'][key]
  if name=='chipyard.jar':
   prior=json.loads(pathlib.Path('/home/kioannou/artifacts/lumixed_pipelined_rounded_id8_sweep_20261126/provenance.json').read_text())
   assert sha(source)==prior['compiled_jar_sha256']
   save(E/'classpath_qualification.json',dict(publication_expected_sha256=expected,available_sha256=sha(source),available_validated_against='pipelined rounded ID8 PPA provenance compiled_jar_sha256',identical_publication_dependency=False,policy='Rebuild all Gemmini and frozen LUMIXED classes; fresh simulations; no silent dependency-identity claim'))
   expected=sha(source)
  else:assert sha(source)==expected,(name,sha(source))
  if not (tc/name).exists():shutil.copy2(source,tc/name)
  assert sha(tc/name)==expected;hashes[name]=sha(tc/name)
 jars=[]
 for name,expected in dep['baseline_dependencies']['scala_jars'].items():
  source=list(pathlib.Path('/home/kioannou/.cache/coursier').rglob(name));assert len(source)==1
  assert sha(source[0])==expected;shutil.copy2(source[0],tc/name);jars.append(tc/name);hashes[name]=expected
 for name,p in [('verilator',TOOLS/'bin/verilator'),('riscv_gcc',TOOLS/'riscv-tools/bin/riscv64-unknown-elf-gcc')]:
  assert sha(p)==dep['baseline_dependencies']['tools'][name]['executable_sha256'];hashes[name]=sha(p)
 plugin=next(pathlib.Path('/home/kioannou/.cache/coursier').rglob('chisel-plugin_2.13.16-6.7.0.jar'));shutil.copy2(plugin,tc/plugin.name);hashes[plugin.name]=sha(plugin)
 configs=[];scala=['package chipyard','import org.chipsalliance.cde.config.Config','import freechips.rocketchip.diplomacy.LazyModule','object PublicationGemminiParameters {']
 # A single baseline family, ID is the ONLY setting changed at each array size.
 for d in [4,8]:
  for ids in [8,16]:
   name=f'PublicationGemmini{d}ID{ids}RocketConfig'
   configs.append(dict(configuration=f'gemmini_{d}x{d}_id{ids}',config_class=name,array=d,ids_per_read_write_pool=ids,FP_bits=32,weight_bits=8,output_bits=32,dataflow='WS',SP_KiB=32,ACC_KiB=4,dma_bits=64,dma_max_bytes=64,acc_read_small_width=False,has_dw_convs=False,scaling=False,num_counter=8,tile_latency=2,R=4))
   scala += [f'  val p{d}_{ids} = gemmini.GemminiFPConfigs.editedBaseline{d}FP32Config.copy(max_in_flight_mem_reqs = {ids})',f'  require(p{d}_{ids}.GEMMINI_EDITED && p{d}_{ids}.dataflow == gemmini.Dataflow.WS)',f'  require(!p{d}_{ids}.acc_read_small_width && !p{d}_{ids}.has_dw_convs)',f'  require(p{d}_{ids}.mvin_scale_args.isEmpty && p{d}_{ids}.mvin_scale_acc_args.isEmpty && p{d}_{ids}.acc_scale_args.isEmpty)',f'  require(p{d}_{ids}.dma_buswidth == 64 && p{d}_{ids}.dma_maxbytes == 64 && p{d}_{ids}.max_in_flight_mem_reqs == {ids})']
 scala += ['}']
 for c in configs:
  d=c['array'];ids=c['ids_per_read_write_pool'];scala += [f'class PublicationGemmini{d}ID{ids} extends Config((site, here, up) => {{', 'case freechips.rocketchip.tile.BuildRoCC => up(freechips.rocketchip.tile.BuildRoCC) ++ Seq((p: org.chipsalliance.cde.config.Parameters) => {','  implicit val q = p', '  implicit val v = implicitly[freechips.rocketchip.diplomacy.ValName]',f'  LazyModule(new gemmini.Gemmini(PublicationGemminiParameters.p{d}_{ids}))','})','})',f'class {c["config_class"]} extends Config(new PublicationGemmini{d}ID{ids} ++ new chipyard.RocketConfig)']
 overlay=E/'PublicationGemminiConfigs.scala';overlay.write_text('\n'.join(scala)+'\n');save(E/'configurations.json',configs)
 # Copy historical test/ref implementation only as starting material; production archives never edited.
 aux=E/'support';aux.mkdir(exist_ok=True)
 for n in ['harness.c','gemmini_edited.h','run_benchmark.py','verify_tiled_reference.py','acceptance.txt']:
  shutil.copy2(ORIGINAL/'generators/LUMIXED/software/GEMMINI_EDITED_QWEN_W8'/n,aux/n)
 xcustom=next(ORIGINAL.glob('**/rocc-software/src/xcustom.h'))
 shutil.copy2(xcustom,aux/'xcustom.h')
 # Original firmware and logical operands are retained read-only, with controlled per-case copies.
 save(E/'dependency_manifest.json',dict(frozen=FROZEN,research=REFS,hashes=hashes,chipyard_base=output(['git','rev-parse','HEAD'],CY),gemmini_upstream=output(['git','rev-parse','HEAD'],gp),sources={str(p.relative_to(ROOT)):sha(p) for p in [*sorted((CY/'generators/LUMIXED/src/main/scala').glob('*.scala')),*sorted((gp/'src/main/scala/gemmini').glob('*.scala')),overlay]}))
 assert snapshot()==before,'Original checkout changed during preparation'
 save(E/'prepared.json',dict(status='PREPARED',timestamp=time.time(),original_unchanged=True))
 print('Prepared',E,flush=True)
if __name__=='__main__':main()
