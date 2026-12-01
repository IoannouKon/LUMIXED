#!/usr/bin/env python3
"""Complete the Rocket/Chipyard rounded matrix; reuse only fully matched evidence."""
import os,json,csv,subprocess,re,gzip,shutil,time,hashlib,argparse,importlib.util,sys
from pathlib import Path
import common as c
OLD=Path(os.environ["ACCURACY_ROOT"])
sys.path.append(str(OLD))
from metrics import metrics,np
ROOT=c.ROOT
def savecsv(path,rows):
 if rows:
  with path.open('w') as f:
   w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def build(b,rf,ys,mode):
 old=OLD/f'build/B{b}_RF{rf}_YS{ys}_{mode}'
 cls=f'RoundedB{b}RF{rf}YS{ys}ID8{mode.title()}'
 existing=old/'sim'/f'simulator-chipyard.harness-{cls}'
 if existing.exists():return existing,dict(method='existing immutable simulator',sha256=c.sha(existing),build=json.loads((old/'complete.json').read_text()))
 # Reuse the identical frozen source/dependency generator, build only missing full SoC models privately.
 spec=importlib.util.spec_from_file_location('numerical_build',OLD/'build.py')
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.jar=lambda:next((OLD/'build').glob('classpath*/generator.jar'))
 (ROOT/'retirement.cpp').write_bytes((OLD/'retirement.cpp').read_bytes())
 sim,folder=module.build((b,rf,ys,8),mode)
 return sim,dict(method='new full SoC build using frozen generator',sha256=c.sha(sim),build=json.loads((folder/'complete.json').read_text()))
def allrows():
 rows=[]
 for f in (ROOT/'raw/rocket').glob('*/result.json'):
  rows.append(json.loads(f.read_text()))
 return sorted(rows,key=lambda r:(r['B'],r['RF'],r['YS'],r['scaling'],-r['W'],r['projection']))
def tables():
 rows=allrows();savecsv(ROOT/'rounded_publication_cycles.csv',rows)
 weighted=[]
 for key in sorted({tuple(r[k] for k in ['B','RF','YS','W','scaling']) for r in rows}):
  group=[r for r in rows if tuple(r[k] for k in ['B','RF','YS','W','scaling'])==key]
  if len(group)!=5:continue
  weighted.append(dict(zip(['B','RF','YS','W','scaling'],key),DMA_ID=8,cases=5,calls=sum(r['occurrences'] for r in group),logical_macs=sum(r['occurrences']*r['R']*r['K']*r['N'] for r in group),**{s:sum(r['occurrences']*r[s] for r in group) for s in ['load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select','total']},boundary='Rocket controller-active PC_*; existing Chipyard memory; no +dramsim'))
 savecsv(ROOT/'weighted_projection_cycles.csv',weighted)
def main():
 p=argparse.ArgumentParser();p.add_argument('--worker',choices=['A','B'],required=True);a=p.parse_args()
 configs=[(8,4,4),(4,4,4)] if a.worker=='A' else [(8,8,2),(16,4,2)]
 replay=OLD/'cache/replay';assert replay.exists()
 # Copy metadata instead of changing any previous results.
 for b,rf,ys in configs:
  for mode in ['unscaled','scaled']:
   sim,provenance=build(b,rf,ys,mode)
   c.save(ROOT/f'manifests/rocket_B{b}_RF{rf}_YS{ys}_{mode}.json',provenance)
   for bits in [8,4,2]:
    for shape in ['Q','K_V','O','GATE_UP','DOWN']:
     ident=f'B{b}_RF{rf}_YS{ys}_ID8_{mode}_W{bits}_{shape}'
     src=OLD/'runs/main'/ident;original=json.loads((src/'result.json').read_text());m=original['metadata']
     folder=ROOT/'raw/rocket'/ident;folder.mkdir(parents=True,exist_ok=True)
     done=folder/'result.json'
     if done.exists():continue
     reuse=OLD/'runs/soc_crosscheck'/ident
     output=None;reuse_ok=False
     if (reuse/'result.json').exists():
      prior=json.loads((reuse/'result.json').read_text())
      reuse_ok=prior['cache_key']['sim']==c.sha(sim) and c.sha(src/'test.riscv')==c.sha(reuse/'test.riscv') and all(prior['metadata'].get(k)==m.get(k) for k in ['input_sha256','weights_sha256','scales_sha256','expected_sha256'])
     if reuse_ok:
      raw=(reuse/'verilator.raw.log').read_bytes();payload=(reuse/'output.bin').read_bytes()
      (folder/'simulator.log').write_bytes(raw);(folder/'output.bin').write_bytes(payload)
      arithmetic=prior['arithmetic'];numeric=prior['metrics']
      command=json.loads((reuse/'simulation.command.json').read_text());elapsed=prior['wall_seconds'];origin='REUSED_MATCHED'
     else:
      command=list(map(str,[sim,'+permissive','+max-cycles=1000000000',f'+loadmem={src}/test.riscv','+permissive-off',src/'test.riscv']))
      env=c.environment();trace=folder/'retirement.bin';env['LUMIXED_TRACE_PATH']=str(trace)
      print('ROCKET RUN',a.worker,ident,flush=True)
      start=time.monotonic()
      with (folder/'simulator.log').open('wb') as out:
       result=subprocess.run(command,cwd=folder,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=5400)
      elapsed=time.monotonic()-start;raw=(folder/'simulator.log').read_bytes()
      assert result.returncode==0,(ident,result.returncode,raw[-1000:])
      marker=re.search(rb'BENCH_BINARY (\d+)\n',raw);assert marker and int(marker[1])==m['R']*m['N']*4
      payload=raw[marker.end():marker.end()+m['R']*m['N']*4];(folder/'output.bin').write_bytes(payload)
      check=subprocess.run([str(replay),str(trace),str(folder/'retirement_reference.bin'),str(m['R']),str(m['N']),str(int(mode=='scaled'))],capture_output=True,text=True,check=True)
      arithmetic=json.loads(check.stdout);assert (folder/'retirement_reference.bin').read_bytes()==payload
      numeric,_=metrics(folder/'output.bin',src/'expected.bin')
      with trace.open('rb') as i,gzip.open(folder/'retirement.bin.gz','wb',compresslevel=1) as o:shutil.copyfileobj(i,o)
      trace.unlink();origin='NEW'
     assert b'BENCH_GUARDS PASS' in raw and b'BENCH_END' in raw
     counters={k.decode():int(v) for k,v in re.findall(rb'(\w+)=(\d+)',re.search(rb'BENCH_CYCLES ([^\n]+)',raw)[1])}
     assert counters['total']==sum(counters[k] for k in ['load_x','generate_brams','load_w_and_select','store_o'])
     assert arithmetic['arithmetic_bit_mismatches']==0
     row=dict(B=b,RF=rf,YS=ys,DMA_ID=8,R=m['R'],K=m['K'],N=m['N'],W=bits,group_size=m['G'],scaling='ON' if mode=='scaled' else 'OFF',projection=shape,occurrences={'Q':28,'K_V':56,'O':28,'GATE_UP':56,'DOWN':28}[shape],evidence_origin=origin,boundary='Rocket controller-active PC_*; existing Chipyard memory; no +dramsim',simulator_sha256=c.sha(sim),elf_sha256=c.sha(src/'test.riscv'),input_sha256=m['input_sha256'],weights_sha256=m['weights_sha256'],scales_sha256=m['scales_sha256'],reference_sha256=m['expected_sha256'],output_sha256=hashlib.sha256(payload).hexdigest(),simulator_exit=0,arithmetic_mismatches=arithmetic['arithmetic_bit_mismatches'],relative_l2=numeric.get('relative_l2'),max_abs=numeric.get('max_abs'),unexpected_nan=numeric['unexpected_nan'],unexpected_inf=numeric['unexpected_inf'],wall_seconds=elapsed,**counters)
     c.save(folder/'simulation.command.json',command)
     c.save(folder/'numerical.json',dict(arithmetic=arithmetic,metrics=numeric))
     c.save(done,row);tables();print('ROCKET COMPLETE',a.worker,ident,counters['total'],origin,flush=True)
 print('ROCKET WORKER DONE',a.worker,flush=True)
if __name__=='__main__':main()
