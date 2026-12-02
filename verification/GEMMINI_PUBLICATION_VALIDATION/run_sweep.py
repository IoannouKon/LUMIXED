#!/usr/bin/env python3
"""Resumable real Rocket/Gemmini Verilator sweep; no Vivado actions."""
import sys
sys.dont_write_bytecode=True
import argparse,fcntl,hashlib,importlib.util,json,math,os,pathlib,re,shutil,struct,subprocess,time,traceback,zipfile
from concurrent.futures import ThreadPoolExecutor,as_completed
from prepare import ROOT,CY,L,E,RAW,CACHE,ORIGINAL,TOOLS,sha,save,cmd,env,snapshot
SHAPES=[('Q',1024,2048,28),('K_V',1024,1024,56),('O',2048,1024,28),('GATE_UP',1024,3072,56),('DOWN',3072,1024,28)]
ARCH=L/'verification/GEMMINI_EDITED_QWEN_W8'
def status(phase,**kw):save(E/'status.json',dict(phase=phase,pid=os.getpid(),timestamp=time.time(),**kw))
def pinned_sources():
 m=json.loads((E/'dependency_manifest.json').read_text())
 for p,v in m['sources'].items():assert sha(ROOT/p)==v,('source drift',p)
 assert snapshot()==json.loads((ROOT/'original-preservation.json').read_text()),'Original checkout changed externally'
 return m

def compile_jar():
 dep=pinned_sources(); tc=CACHE/'toolchain'; target=tc/'publication-generator.jar';complete=tc/'generator_complete.json'
 key=hashlib.sha256(json.dumps(dep,sort_keys=True).encode()).hexdigest()
 if complete.exists() and target.exists():
  old=json.loads(complete.read_text())
  if old['key']==key and old['sha256']==sha(target):return target
 cls=CACHE/'classes';cls.mkdir(exist_ok=True)
 jars=[tc/f'scala-{n}-2.13.16.jar' for n in ['compiler','library','reflect']]
 src=[*sorted((CY/'generators/gemmini/src/main/scala/gemmini').glob('*.scala')),*sorted((CY/'generators/LUMIXED/src/main/scala').glob('*.scala')),CY/'generators/chipyard/src/main/scala/config/GemminiEditedConfigs.scala',E/'PublicationGemminiConfigs.scala']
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

def build(c):
 jar=compile_jar();folder=CACHE/'build'/c['configuration'];folder.mkdir(parents=True,exist_ok=True)
 sim=folder/'simulator';key=dict(jar_sha256=sha(jar),config=c,verilator_sha256=sha(TOOLS/'bin/verilator'),makefile_sha256=sha(CY/'sims/verilator/Makefile'))
 complete=folder/'complete.json'
 if complete.exists() and sim.exists():
  prev=json.loads(complete.read_text())
  if prev['key']==key and prev['simulator_sha256']==sha(sim):return sim
 status('BUILD',configuration=c['configuration'])
 args=[TOOLS/'bin/make','-f',CY/'sims/verilator/Makefile','-j2',f'base_dir={CY}',f'sim_dir={folder}',f'sim={sim}',f'CONFIG={c["config_class"]}','CONFIG_PACKAGE=chipyard',f'GENERATOR_CLASSPATH={jar}',f'TAPEOUT_CLASSPATH={CACHE}/toolchain/tapeout.jar','SBT=/bin/false','CHIPYARD_SCALA_SOURCES=','CHIPYARD_VLOG_SOURCES=','TAPEOUT_SCALA_SOURCES=','TAPEOUT_VLOG_SOURCES=','SCALA_BUILDTOOL_DEPS=','SBT_SOURCES=',f'JAVA_TMP_DIR={CACHE}/tmp','NUMACTL=0','-o',str(CACHE/'toolchain/tapeout.jar')]
 cmd(args,folder/'build.log',folder,env(),14400)
 assert sim.exists(); save(complete,dict(key=key,simulator_sha256=sha(sim),files={str(p.relative_to(folder)):sha(p) for p in folder.glob('generated-src/**/Gemmini.sv')},memory_model='SimDRAM mm_magic, no +dramsim; default Chipyard RocketConfig'))
 return sim

def refmodule():
 p=L/'software/tests/src/prepare_test_vectors.py';spec=importlib.util.spec_from_file_location('reference_math',p);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);return m

def embedded(elf,symbol,count):
 """Independently verify logical operands really embedded in replayed firmware."""
 nm=subprocess.check_output([TOOLS/'riscv-tools/bin/riscv64-unknown-elf-nm','-n',elf],text=True)
 line=next(x for x in nm.splitlines() if x.split()[-1]==symbol);addr=int(line.split()[0],16)
 b=elf.read_bytes();assert b[:6]==b'\x7fELF\x02\x01'
 phoff=struct.unpack_from('<Q',b,32)[0];size,num=struct.unpack_from('<HH',b,54)
 for i in range(num):
  typ,flags,off,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,phoff+i*size)
  if typ==1 and va<=addr and addr+count<=va+fs:return b[off+addr-va:off+addr-va+count]
 raise ValueError(f'No ELF segment for {symbol}')

def fixture(c,name,k,n,smoke=False):
 relative=pathlib.Path('smoke' if smoke else 'logs')/f'edited_{c["array"]}x{c["array"]}'/name
 archive=ARCH/relative; assert archive.exists(),archive
 src=CACHE/'firmware_archive'/relative;src.mkdir(parents=True,exist_ok=True)
 for item in ['result.json','evidence_hashes.json','x.bin','w.bin','harness.c','gemmini_edited.h','vectors.S','include/gemmini_params.h']:
  dst=src/item;dst.parent.mkdir(parents=True,exist_ok=True)
  if not dst.exists() or sha(dst)!=sha(archive/item):shutil.copy2(archive/item,dst)
 firmware=archive/'test.riscv'
 if not firmware.exists():firmware=ORIGINAL/'generators/LUMIXED/verification/GEMMINI_EDITED_QWEN_W8'/relative/'test.riscv'
 expected_firmware=json.loads((archive/'evidence_hashes.json').read_text())['test.riscv']
 assert sha(firmware)==expected_firmware,('firmware archive hash mismatch',firmware)
 if not (src/'test.riscv').exists():shutil.copy2(firmware,src/'test.riscv')
 assert sha(src/'test.riscv')==expected_firmware
 result=json.loads((src/'result.json').read_text());assert result['result']=='PASS' and result['simulator_exit']==0 and result['guards']=='PASS'
 for p,v in json.loads((src/'evidence_hashes.json').read_text()).items():
  if p in ['test.riscv','x.bin','w.bin','harness.c','gemmini_edited.h','include/gemmini_params.h']:assert sha(src/p)==v,('archive corrupt',src/p)
 assert sha(src/'harness.c')==sha(E/'support/harness.c');assert sha(src/'gemmini_edited.h')==sha(E/'support/gemmini_edited.h')
 xb=(src/'x.bin').read_bytes();wb=(src/'w.bin').read_bytes();assert len(xb)==4*k*4 and len(wb)==k*n
 assert embedded(src/'test.riscv','inputs',len(xb))==xb
 assert embedded(src/'test.riscv','weights',len(wb))==wb
 if not smoke:
  for branch,rel in [('publication-cycle-validation','verification/PUBLICATION_CYCLE_VALIDATION/rounded_publication_cycles.csv'),('id16-publication-evaluation','verification/ID16_PUBLICATION_EVALUATION/id16_projection_cycles.csv')]:
   import csv
   rows=list(csv.DictReader((ROOT/'research'/branch/rel).open())); rows=[r for r in rows if r['W']=='8' and int(r['K'])==k and int(r['N'])==n]
   assert rows
   assert all(r['input_sha256']==sha(src/'x.bin') for r in rows),('X mismatch',name)
   # LUMIXED W column-major; Gemmini row-major, exact byte transpose only.
   import numpy as np
   column=np.frombuffer(wb,dtype=np.uint8).reshape(k,n).T.copy().tobytes();wh=hashlib.sha256(column).hexdigest()
   assert all(r['weights_sha256']==wh for r in rows),('W mismatch',name)
 return src

def reference(xb,wb,k,n,dim):
 import numpy as np
 m=refmodule();words=struct.unpack('<'+'I'*(len(xb)//4),xb)
 if k==1:
  w=[v-256 if v>=128 else v for v in wb]
  out=[m.fixed_to_fp32_bits(m.fp_fixed(words[r],32)*w[j],149) for r in range(4) for j in range(n)]
  return struct.pack('<'+'I'*len(out),*out),struct.pack('<'+'I'*len(out),*out)
 quantum=1<<(149-12);vals=[m.fp_fixed(v,32) for v in words]
 assert all(v%quantum==0 for v in vals);x=np.array([v//quantum for v in vals],dtype=np.int64).reshape(4,k)
 w=np.frombuffer(wb,dtype=np.int8).astype(np.int64).reshape(k,n)
 assert int(np.max(np.abs(x)))<=4096 and dim*4096*128<2**24 and k*4096*128<2**31
 acc=np.zeros((4,n),dtype=np.int64)
 # Exact DIM-wide PE dot; FP32 RNE accumulator addition in increasing K order.
 for base in range(0,k,dim):
  acc+=x[:,base:base+dim]@w[base:base+dim,:]
  a=np.abs(acc); shifts=np.maximum(0,np.floor(np.log2(np.maximum(a,1))).astype(np.int64)+1-24)
  q=a>>shifts;rem=a-(q<<shifts);half=np.where(shifts>0,1<<np.maximum(0,shifts-1),0)
  inc=(shifts>0)&((rem>half)|((rem==half)&((q&1)!=0)))
  acc=np.where(acc<0,-1,1)*((q+inc.astype(np.int64))<<shifts)
 exact=x@w
 def pack(a):return struct.pack('<'+'I'*a.size,*[m.fixed_to_fp32_bits(int(v),12) for v in a.flat])
 return pack(acc),pack(exact)

def metrics(payload,exact):
 import numpy as np
 a=np.frombuffer(payload,dtype='<f4').astype(np.float64);b=np.frombuffer(exact,dtype='<f4').astype(np.float64);d=a-b
 assert np.isfinite(a).all(),'Unexpected NaN/Inf'
 def ordered(p):
  x=np.frombuffer(p,dtype='<u4').astype(np.int64);return np.where(x>>31,0xffffffff-x,x|0x80000000)
 nz=b!=0
 return dict(elements=len(a),exact_math_bit_matches=sum(x==y for x,y in zip(struct.iter_unpack('<I',payload),struct.iter_unpack('<I',exact))),max_absolute_error=float(np.max(np.abs(d))),max_relative_error=float(np.max(np.abs(d[nz]/b[nz]))) if nz.any() else 0.,rmse=float(np.sqrt(np.mean(d*d))),relative_l2=float(np.linalg.norm(d)/np.linalg.norm(b)) if np.linalg.norm(b) else 0.,max_ulp_error=int(np.max(np.abs(ordered(payload)-ordered(exact)))),unexpected_nonfinite=0)

def execute(c,sim,name,k,n,occ,smoke=False):
 src=fixture(c,name,k,n,smoke);folder=RAW/('smoke' if smoke else 'cases')/c['configuration']/name;folder.mkdir(parents=True,exist_ok=True)
 key=dict(config=c,simulator_sha256=sha(sim),firmware_sha256=sha(src/'test.riscv'),x_sha256=sha(src/'x.bin'),w_row_sha256=sha(src/'w.bin'),reference_impl_sha256=sha(pathlib.Path(__file__)),reference_math_sha256=sha(L/'software/tests/src/prepare_test_vectors.py'),support_sha256={p:sha(E/'support'/p) for p in ['harness.c','gemmini_edited.h']})
 done=folder/'result.json'
 if done.exists():
  old=json.loads(done.read_text())
  if old.get('key')==key and old.get('result')=='PASS' and old.get('output_sha256')==sha(folder/'output.bin') and old.get('simulator_exit')==0 and old.get('guards')=='PASS':
   valid=all(sha(folder/f)==key[k] for k,f in [('firmware_sha256','test.riscv'),('x_sha256','x.bin'),('w_row_sha256','w.bin')])
   valid=valid and (folder/'output.bin').read_bytes()==(folder/'tiled_reference.bin').read_bytes()
   if valid:return old
  attempt=folder/'attempts'/time.strftime('%Y%m%d_%H%M%S');attempt.mkdir(parents=True,exist_ok=True)
  for p in list(folder.iterdir()):
   if p.is_file():shutil.move(p,attempt/p.name)
 for p in ['test.riscv','x.bin','w.bin','harness.c','gemmini_edited.h','vectors.S']:shutil.copy2(src/p,folder/p)
 save(folder/'input_provenance.json',dict(source=str(src),firmware_runtime='Self-contained archived soft-float ELF replay, byte-identical; no relinking or CPU GEMM emulation',logical_operand_identity='verified against ID8 and ID16 rounded W8 publication rows; only weight memory transpose',key=key))
 row=dict(configuration=c['configuration'],array=c['array'],DMA_ID=c['ids_per_read_write_pool'],projection=name,R=4,K=k,N=n,occurrences=occ,result='FAIL',key=key,input_sha256=key['x_sha256'],weight_row_major_sha256=key['w_row_sha256'],firmware_sha256=key['firmware_sha256'],simulator_sha256=key['simulator_sha256'],reference_impl_sha256=key['reference_impl_sha256'])
 try:
  start=time.monotonic();cmd([sim,'+permissive','+max-cycles=1000000000',f'+loadmem={folder}/test.riscv','+permissive-off',folder/'test.riscv'],folder/'simulator.log',folder,env(),14400);row['wall_seconds']=time.monotonic()-start
  raw=(folder/'simulator.log').read_bytes();marker=re.search(rb'GEMMINI_BINARY (\d+)\n',raw);assert marker and int(marker[1])==4*n*4
  offset=marker.end();payload=raw[offset:offset+4*n*4];assert len(payload)==4*n*4 and raw[offset+4*n*4:].startswith(b'\nGEMMINI_END\n')
  assert b'GEMMINI_GUARDS PASS' in raw and b'GEMMINI_GUARDS FAIL' not in raw
  (folder/'output.bin').write_bytes(payload)
  own,exact=reference((folder/'x.bin').read_bytes(),(folder/'w.bin').read_bytes(),k,n,c['array']);(folder/'tiled_reference.bin').write_bytes(own);(folder/'exact_math_reference.bin').write_bytes(exact)
  got=list(struct.iter_unpack('<I',payload));expected=list(struct.iter_unpack('<I',own));mismatch=[dict(index=i,actual=f'{a[0]:08x}',expected=f'{b[0]:08x}') for i,(a,b) in enumerate(zip(got,expected)) if a!=b]
  save(folder/'verification.json',dict(reference='Exact integer dyadic PE tiles, FP32 RNE accumulator after each DIM-wide K tile; K=1 exact RNE product',mismatches=mismatch,**metrics(payload,exact)))
  assert not mismatch,f'{len(mismatch)} tiled FP32 arithmetic mismatches'
  cc=re.search(rb'GEMMINI_CYCLES invocation=(\d+) setup=(\d+) controller_active=(\d+) ld_only=(\d+) st_only=(\d+) ex_only=(\d+) ld_st=(\d+) ld_ex=(\d+) st_ex=(\d+) ld_st_ex=(\d+) execute_active=(\d+)',raw);assert cc
  keys=['invocation','setup','controller_active','ld_only','st_only','ex_only','ld_st','ld_ex','st_ex','ld_st_ex','execute_active'];cycles=dict(zip(keys,map(int,cc.groups())))
  assert cycles['controller_active']==sum(cycles[k] for k in keys[3:10])
  row.update(result='PASS',simulator_exit=0,guards='PASS',arithmetic_mismatches=0,bit_exact_tiled_matches=len(expected),output_sha256=sha(folder/'output.bin'),**metrics(payload,exact),**cycles)
 except Exception as ex:
  row.update(error=str(ex),traceback=traceback.format_exc());save(folder/'failure.json',row)
 save(done,row);print(c['configuration'],name,row['result'],flush=True)
 return row

def pin_cpus():
 path=ROOT/'cpu_affinity.json'
 if path.exists():cpus=json.loads(path.read_text())['cpus']
 else:
  def ticks():return {int(s[0][3:]):[int(v) for v in s[1:]] for s in (x.split() for x in pathlib.Path('/proc/stat').read_text().splitlines()) if re.fullmatch(r'cpu\d+',s[0])}
  a=ticks();time.sleep(.4);b=ticks();eligible=os.sched_getaffinity(0)
  idle={c:(b[c][3]+b[c][4]-a[c][3]-a[c][4])/max(1,sum(b[c])-sum(a[c])) for c in eligible}
  cpus=sorted(sorted(eligible,key=lambda c:idle[c],reverse=True)[:2]);save(path,dict(cpus=cpus,workers=2,nice=10,initial_idle_fraction=idle))
 assert len(cpus)==2 and set(cpus)<=os.sched_getaffinity(0);os.sched_setaffinity(0,cpus);os.nice(10)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--smoke-only',action='store_true');args=parser.parse_args()
 lock=(ROOT/'runner.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);pin_cpus();pinned_sources()
 configs=json.loads((E/'configurations.json').read_text())
 status('STARTED',expected_primary=20,cpus=sorted(os.sched_getaffinity(0)),max_workers=2)
 first=build(configs[0]);gate=execute(configs[0],first,'partial_tail',33,7,0,True);assert gate['result']=='PASS',gate
 save(E/'representative_smoke.json',dict(result='PASS',configuration=configs[0]['configuration'],case='partial_tail',elements=gate['elements'],cycles=gate['controller_active'],raw=str(RAW/'smoke'/configs[0]['configuration']/'partial_tail')))
 if args.smoke_only:status('SMOKE_PASSED');return
 sims={configs[0]['configuration']:first}
 # Sequential simulator builds; two make workers maximum. Smoke each new build before primary cases.
 for c in configs:
  sim=sims.get(c['configuration']) or build(c);sims[c['configuration']]=sim
  for name,k,n in [('fp32_directed',1,4),('partial_tail',33,7),('multi_k_chunk',257,65)]:
   r=execute(c,sim,name,k,n,0,True)
   if r['result']!='PASS':raise RuntimeError('Smoke gate failure: '+str(r))
 # A maximum of two independent simulator processes, each single-threaded, on two CPUs total.
 failures=[]
 status('PRIMARY_SWEEP',expected=20)
 with ThreadPoolExecutor(max_workers=2) as pool:
  jobs=[pool.submit(execute,c,sims[c['configuration']],name,k,n,occ) for c in configs for name,k,n,occ in SHAPES]
  for future in as_completed(jobs):
   r=future.result()
   if r['result']!='PASS':failures.append(r)
   records=list((RAW/'cases').glob('*/*/result.json'));status('PRIMARY_SWEEP',completed=len(records),failed=len(failures),expected=20)
 cmd([sys.executable,E/'finalize.py'],ROOT/'logs/finalize.log',ROOT,env(),7200)
 if failures:raise RuntimeError(f'{len(failures)} primary failures; evidence retained')
 status('COMPLETE',passed=20,expected=20,summary=str(E/'RESULTS.md'))
if __name__=='__main__':
 try:main()
 except Exception as ex:
  status('FAILED',error=str(ex),traceback=traceback.format_exc())
  if (E/'finalize.py').exists():
   try:cmd([sys.executable,E/'finalize.py','--allow-partial'],ROOT/'logs/finalize-partial.log',ROOT,env(),7200)
   except Exception:pass
  raise
