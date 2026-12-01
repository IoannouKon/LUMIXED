#!/usr/bin/env python3
import argparse,sys,json
import common as c
import run
from data import archived,SHAPES,exact_dataset
from direct_build import build_direct
def execute(config,mode,bits,case,dataset,meta,suite="main",sim=None):
 if sim is None:sim,_=build_direct(config,mode)
 meta=dict(meta,simulation_scope="accelerator-only unchanged RTL including DMA",
           memory_profile="Ordered TileLink 8-byte responses, fixed 6-cycle latency, A ready always")
 original=run.subprocess.run
 def wrapped(cmd,*args,**kwargs):
  if str(cmd[0])==str(sim):
   b,rf,ys,ids=config
   folder=c.ROOT/"runs"/suite/f"B{b}_RF{rf}_YS{ys}_ID{ids}_{mode}_W{bits}_{case}"
   command=[sim,meta["R"],meta["K"],meta["N"],bits,b,rf,ys,meta["G"],folder/"input.bin",folder/"weights.bin",folder/"scales.bin" if meta["G"] else "-"]
   c.save(folder/"simulation.command.json",list(map(str,command)))
   return original(list(map(str,command)),*args,**kwargs)
  return original(cmd,*args,**kwargs)
 run.subprocess.run=wrapped
 try:return run.execute(config,mode,bits,case,dataset,meta,suite,sim)
 finally:run.subprocess.run=original
def smoke(config,mode,sim):
 import random,struct
 rng=random.Random(101);r,k,n=4,64,8;g=32 if mode=="scaled" else 0
 x=[struct.unpack("<I",struct.pack("<f",rng.uniform(-2,2)))[0] for _ in range(r*k)]
 w=[rng.randrange(-128,128) for _ in range(k*n)];sc=[0x3b91,0xbb27,1,0x8001,0,0x8000,0x7bff,0x0400]*(k//32) if g else []
 dst,meta=exact_dataset(c.ROOT/f"datasets/direct_smoke/{mode}",x,w,sc,r,k,n,8,g,"direct_harness_smoke")
 result=execute(config,mode,8,"initial",dst,meta,"direct_smoke",sim)
 if result["result"]!="COMPLETE":raise RuntimeError(result.get("error"))
def main():
 p=argparse.ArgumentParser();p.add_argument("--config",nargs=4,type=int,default=[8,4,4,8]);p.add_argument("--mode",choices=["scaled","unscaled"])
 p.add_argument("--smoke-only",action="store_true");p.add_argument("--cases",nargs="+")
 a=p.parse_args();config=tuple(a.config)
 for mode in ([a.mode] if a.mode else ["unscaled","scaled"]):
  sim,_=build_direct(config,mode);smoke(config,mode,sim)
  if a.smoke_only:continue
  for bits in [8,4,2]:
   for shape in SHAPES:
    if a.cases and shape[0] not in a.cases:continue
    dst,meta=archived(config,mode,bits,shape);execute(config,mode,bits,shape[0],dst,meta,"main",sim)
 print("DIRECT CONFIGURATION FINISHED",config,flush=True)
if __name__=="__main__":main()
