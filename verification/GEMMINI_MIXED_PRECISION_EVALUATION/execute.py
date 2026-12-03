import sys
sys.dont_write_bytecode=True
from common import *
import re,struct
from data import firmware,reference,REF,SHAPES
from build import build,status

def symbol(elf,name):
 return int(next(l.split()[0] for l in subprocess.check_output([TOOLS/'riscv-tools/bin/riscv64-unknown-elf-nm',elf],text=True).splitlines() if l.split()[-1]==name),16)
def execute(c,sim,name,k,n,calls,smoke=False):
 fw=firmware(c,name,k,n,smoke);d=RAW/('smoke' if smoke else 'cases')/c['configuration']/name;d.mkdir(parents=True,exist_ok=True)
 key=dict(config=c,simulator_sha256=sha(sim),firmware_sha256=sha(fw/'test.riscv'),x_sha256=sha(fw/'x.bin'),w_sha256=sha(fw/'w.bin'),reference_sha256=sha(E/'data.py'))
 done=d/'result.json'
 if done.exists():
  old=json.loads(done.read_text())
  if old.get('key')==key and old.get('result')=='PASS' and sha(d/'output.bin')==old['output_sha256']:return old
  a=d/'attempts'/str(time.time_ns());a.mkdir(parents=True,exist_ok=True)
  for p in list(d.iterdir()):
   if p.is_file():shutil.move(p,a/p.name)
 for p in ['test.riscv','x.bin','w.bin']:shutil.copy2(fw/p,d/p)
 row=dict(configuration=c['configuration'],array=c['array'],weight_bits=c['weight_bits'],DMA_ID=c['ids'],projection=name,R=4,K=k,N=n,calls=calls,key=key,result='FAIL')
 try:
  wb=symbol(d/'test.riscv','weights');we=wb+(d/'w.bin').stat().st_size
  args=[sim,'+permissive','+max-cycles=1000000000',f'+loadmem={d}/test.riscv',f'+TRAFFIC_LOG={d}/traffic.log',f'+WEIGHT_START={wb:x}',f'+WEIGHT_END={we:x}','+permissive-off',d/'test.riscv']
  start=time.monotonic();cmd(args,d/'simulator.log',d,env(),14400);row['wall_seconds']=time.monotonic()-start
  raw=(d/'simulator.log').read_bytes();assert b'GEMMINI_GUARDS PASS' in raw
  marker=re.search(rb'GEMMINI_BINARY (\d+)\n',raw);assert marker and int(marker[1])==16*n
  payload=raw[marker.end():marker.end()+16*n];assert raw[marker.end()+16*n:].startswith(b'\nGEMMINI_END\n')
  (d/'output.bin').write_bytes(payload);expect=reference((d/'x.bin').read_bytes(),(d/'w.bin').read_bytes(),k,n,c['array'],c['weight_bits']);(d/'reference.bin').write_bytes(expect)
  mismatches=sum(x!=y for x,y in zip(struct.iter_unpack('<I',payload),struct.iter_unpack('<I',expect)))
  assert mismatches==0,f'{mismatches} FP32 tiled-reference bit mismatches'
  cc=re.search(rb'GEMMINI_CYCLES invocation=(\d+) setup=(\d+) controller_active=(\d+) ld_only=(\d+) st_only=(\d+) ex_only=(\d+) ld_st=(\d+) ld_ex=(\d+) st_ex=(\d+) ld_st_ex=(\d+) execute_active=(\d+)',raw);assert cc
  keys=['invocation','setup','controller_active','ld_only','st_only','ex_only','ld_st','ld_ex','st_ex','ld_st_ex','execute_active'];counts=dict(zip(keys,map(int,cc.groups())));assert counts['controller_active']==sum(counts[k] for k in keys[3:10])
  traffic={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',(d/'traffic.log').read_text())};assert traffic['weight_requests']>0 and traffic['weight_bytes']>=len((d/'w.bin').read_bytes());assert traffic['put_mask_bytes']==16*n
  import numpy as np
  from data import unpack
  ww=unpack((d/'w.bin').read_bytes(),k,n,c['weight_bits']).astype(np.int64)
  xx=[REF.fp_fixed(v[0],32) for v in struct.iter_unpack('<I',(d/'x.bin').read_bytes())];exact=[]
  for r in range(4):
   for col in range(n):exact.append(REF.fixed_to_fp32_bits(sum(xx[r*k+i]*int(ww[i,col]) for i in range(k)),149))
  bits=list(struct.iter_unpack('<I',payload));exact_bytes=struct.pack('<'+'I'*len(exact),*exact)
  a=np.frombuffer(payload,'<f4').astype(np.float64);b=np.frombuffer(exact_bytes,'<f4').astype(np.float64);assert np.isfinite(a).all();diff=a-b;nonzero=b!=0
  order=lambda p:np.where((p>>31)!=0,0xffffffff-p,p|0x80000000)
  actual_bits=np.frombuffer(payload,'<u4').astype(np.int64);target=np.array(exact,np.int64)
  metrics=dict(exact_math_bit_matches=sum(v[0]==e for v,e in zip(bits,exact)),relative_l2=float(np.linalg.norm(diff)/np.linalg.norm(b)) if np.linalg.norm(b) else 0.,mae=float(np.mean(np.abs(diff))),rmse=float(np.sqrt(np.mean(diff**2))),max_absolute_error=float(np.max(np.abs(diff))),max_relative_error=float(np.max(np.abs(diff[nonzero]/b[nonzero]))) if nonzero.any() else 0.,max_ulp_error=int(np.max(np.abs(order(actual_bits)-order(target)))))
  row.update(result='PASS',elements=4*n,bit_mismatches=0,guards='PASS',simulator_exit=0,output_sha256=sha(d/'output.bin'),logical_weight_sha256=sha(fw.parent.parent.parent/'fixtures'/f'W{c["weight_bits"]}_{name}'/'logical_w.int8.bin') if False else sha(CACHE/'fixtures'/f'W{c["weight_bits"]}_{name}'/'logical_w.int8.bin'),packed_weight_bytes=len((d/'w.bin').read_bytes()),array_issue_utilization_estimate=4*k*n/(c['array']**2*counts['controller_active']),tile_count=((4+c['array']-1)//c['array'])*((k+c['array']-1)//c['array'])*((n+c['array']-1)//c['array']),**counts,**traffic,**metrics)
 except Exception as ex:row.update(error=str(ex),traceback=__import__('traceback').format_exc());save(d/'failure.json',row)
 save(done,row);print(c['configuration'],name,row['result'],row.get('error',''),flush=True);return row
if __name__=='__main__':
 os.sched_setaffinity(0,{6,18});os.nice(10);c=next(c for c in json.loads((E/'configuration_manifest.json').read_text()) if c['configuration']==sys.argv[1]);sim=build(c)
 for name,k,n in [('fp32_precision',1,1<<c['weight_bits']),('partial_tail',33,7),('multi_k_chunk',257,65)]:
  r=execute(c,sim,name,k,n,0,True);assert r['result']=='PASS',r
 save(E/('initial_smoke_'+c['configuration']+'.json'),dict(result='PASS',cases=3))
