#!/usr/bin/env python3
"""Read hardware FSM counters from unchanged RTL; compare same-profile saved outputs."""
import argparse,os,json,subprocess,re,hashlib,struct,csv,time
from pathlib import Path
import common as c
OLD=Path(os.environ["ACCURACY_ROOT"])
def savecsv(path,rows):
 if rows:
  with path.open('w') as f:
   w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def execute(exe,dataset,r,k,n,bits,b,rf,ys,g,folder,wave=False):
 folder.mkdir(parents=True,exist_ok=True)
 cmd=list(map(str,[exe,r,k,n,bits,b,rf,ys,g,dataset/'input.bin',dataset/'weights.bin',dataset/'scales.bin' if g else '-']))
 env=os.environ.copy()
 if wave:env["CYCLE_VCD"]=str(folder/'controller.vcd')
 c.save(folder/'simulation.command.json',dict(arguments=cmd,environment={"CYCLE_VCD":env.get("CYCLE_VCD")},measurement="Original PC_* hardware registers after controller/DMA drain"))
 start=time.monotonic()
 with (folder/'simulator.log').open('wb') as out:
  result=subprocess.run(cmd,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=600)
 raw=(folder/'simulator.log').read_bytes()
 assert result.returncode==0 and b'BENCH_GUARDS PASS' in raw and b'BENCH_END' in raw,(folder,raw[-1500:])
 marker=re.search(rb'BENCH_BINARY (\d+)\n',raw);assert marker and int(marker[1])==r*n*4
 payload=raw[marker.end():marker.end()+r*n*4];(folder/'output.bin').write_bytes(payload)
 cycles={x.decode():int(v) for x,v in re.findall(rb'(\w+)=(\d+)',re.search(rb'BENCH_CYCLES ([^\n]+)',raw)[1])}
 row=dict(**cycles,simulator_exit=result.returncode,output_sha256=hashlib.sha256(payload).hexdigest(),wall_seconds=time.monotonic()-start)
 c.save(folder/'result.json',row);return row
def controlled():
 models=json.loads((c.ROOT/'cache/models.json').read_text());rows=[]
 for bits in [8,4,2]:
  for k in [32,33,64,96,384]:
   r,n=4,8;ds=c.ROOT/f'raw/control_inputs/W{bits}_K{k}';ds.mkdir(parents=True,exist_ok=True)
   x=[(i%7)-3 for i in range(r*k)];w=[((j*3+1)%3)-1 for j in range(k*n)]
   # Use both signs with a bounded 1/16 activation lattice; every intermediate exact.
   w=[((i+i//k)%3)-1 for i in range(k*n)]
   packed=bytearray((k*n*bits+7)//8)
   for i,v in enumerate(w):packed[i*bits//8]|=(v&((1<<bits)-1))<<((i*bits)%8)
   (ds/'input.bin').write_bytes(struct.pack('<'+'f'*len(x),*[v/16 for v in x]));(ds/'weights.bin').write_bytes(packed)
   expected=struct.pack('<'+'f'*(r*n),*[sum(x[y*k+j]*w[col*k+j] for j in range(k))/16 for y in range(r) for col in range(n)])
   (ds/'expected.bin').write_bytes(expected)
   results={}
   for arithmetic in ['exact','rounded']:
    folder=c.ROOT/f'raw/controlled/{arithmetic}_W{bits}_K{k}'
    res=execute(models[arithmetic],ds,r,k,n,bits,8,4,4,0,folder,wave=True)
    assert (folder/'output.bin').read_bytes()==expected
    results[arithmetic]=res
   e,z=results['exact'],results['rounded']
   rows.append(dict(B=8,RF=4,YS=4,DMA_ID=8,R=r,K=k,N=n,W=bits,scaling='OFF',k_windows=(k+32*(1<<(8-bits))-1)//(32*(1<<(8-bits))),**{f'exact_{s}':e[s] for s in e if s not in ['wall_seconds','output_sha256']},**{f'rounded_{s}':z[s] for s in z if s not in ['wall_seconds','output_sha256']},**{f'delta_{s}':z[s]-e[s] for s in ['load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select','total']}))
   print('CONTROL',bits,k,'delta',rows[-1]['delta_total'],flush=True)
 savecsv(c.ROOT/'exact_vs_rounded_cycles.csv',rows)
def link_reused():
 models=json.loads((c.ROOT/'cache/models.json').read_text());receipt=[]
 for b,rf,ys in [(4,4,4),(8,4,4),(8,8,2),(16,4,2)]:
  for mode in ['unscaled','scaled']:
   old=OLD/f'build/B{b}_RF{rf}_YS{ys}_{mode}/direct';obj=old/'obj';out=c.ROOT/f'cache/models/B{b}_RF{rf}_YS{ys}_{mode}';out.mkdir(parents=True,exist_ok=True)
   text=(obj/'VAccuracy___024root.h').read_text();pending='d.rootp->LUMIXEDExample__DOT__roundedPending' if 'LUMIXEDExample__DOT__roundedPending;' in text else '0'
   header=(c.ROOT/'cache/control_rounded/model_signals.h').read_text()
   header=header.replace('d.rootp->LUMIXEDExample__DOT__roundedPending',pending)
   (out/'model_signals.h').write_text(header)
   inc=c.CY/'.conda-env/share/verilator/include'
   exe=out/'simulator'
   cmd=['g++','-O2','-std=c++17','-pthread',f'-I{obj}',f'-I{inc}',f'-I{inc}/vltstd',f'-I{out}',str(c.ROOT/'cycle_driver.cpp'),str(c.ROOT/'dpi_stub.cpp'),str(obj/'VAccuracy__ALL.a'),*[str(obj/x) for x in ['verilated.o','verilated_threads.o','verilated_dpi.o'] if (obj/x).exists()],'-latomic','-o',str(exe)]
   c.run(cmd,out,out/'link.log')
   receipt.append(dict(B=b,RF=rf,YS=ys,mode=mode,executable=str(exe),executable_sha256=c.sha(exe),reused_rtl_library_sha256=c.sha(obj/'VAccuracy__ALL.a'),original_build=json.loads((old/'complete.json').read_text()),measurement_driver_sha256=c.sha(c.ROOT/'cycle_driver.cpp')))
 c.save(c.ROOT/'model_reuse_manifest.json',receipt);return receipt
def sweep():
 receipt=link_reused();rows=[]
 for item in receipt:
  b,rf,ys,mode=[item[x] for x in ['B','RF','YS','mode']]
  for bits in [8,4,2]:
   for shape in ['Q','K_V','O','GATE_UP','DOWN']:
    case=OLD/f'runs/main/B{b}_RF{rf}_YS{ys}_ID8_{mode}_W{bits}_{shape}';meta=json.loads((case/'result.json').read_text());m=meta['metadata']
    folder=c.ROOT/f'raw/rounded/B{b}_RF{rf}_YS{ys}_{mode}_W{bits}_{shape}'
    if (folder/'result.json').exists():res=json.loads((folder/'result.json').read_text())
    else:res=execute(item['executable'],case,m['R'],m['K'],m['N'],bits,b,rf,ys,m['G'],folder)
    assert res['output_sha256']==meta['output_sha256'],folder
    rows.append(dict(B=b,RF=rf,YS=ys,DMA_ID=8,R=m['R'],K=m['K'],N=m['N'],W=bits,group_size=m['G'],scaling='ON' if mode=='scaled' else 'OFF',projection=shape,occurrences={'Q':28,'K_V':56,'O':28,'GATE_UP':56,'DOWN':28}[shape],memory_profile='ordered TileLink latency6; fixed addresses; no Rocket',measurement='Original PC_* controller-active counters',output_matches_archived_rounded=True,input_sha256=m['input_sha256'],weights_sha256=m['weights_sha256'],scales_sha256=m['scales_sha256'],reference_sha256=m['expected_sha256'],**res))
    savecsv(c.ROOT/'rounded_tilelink_cycles.csv',rows)
    print('SWEEP',len(rows),b,rf,ys,mode,bits,shape,res['total'],flush=True)
 assert len(rows)==120
 weighted=[]
 for item in receipt:
  for bits in [8,4,2]:
   selected=[r for r in rows if (r['B'],r['RF'],r['YS'],r['scaling'],r['W'])==(item['B'],item['RF'],item['YS'],'ON' if item['mode']=='scaled' else 'OFF',bits)]
   assert len(selected)==5
   weighted.append(dict(B=item['B'],RF=item['RF'],YS=item['YS'],DMA_ID=8,W=bits,scaling=selected[0]['scaling'],calls=sum(r['occurrences'] for r in selected),logical_macs=sum(r['R']*r['K']*r['N']*r['occurrences'] for r in selected),**{s:sum(r[s]*r['occurrences'] for r in selected) for s in ['load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select','total']},boundary='accelerator-only PC_*; ordered TileLink latency6'))
 savecsv(c.ROOT/'weighted_tilelink_cycles.csv',weighted)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--controlled',action='store_true');p.add_argument('--sweep',action='store_true');a=p.parse_args()
 if a.controlled:controlled()
 if a.sweep:sweep()
