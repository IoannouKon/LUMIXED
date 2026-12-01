#!/usr/bin/env python3
import argparse,json,struct,random,shutil
from pathlib import Path
import common as c
import build
from data import exact_dataset
from run import execute
def raw(f):return struct.unpack("<I",struct.pack("<f",f))[0]
PATTERNS=["cancellation","exponent_gap","rounding_ties","subnormals","finite_intermediate_overflow","gaussian"]
def stress(bits,pattern,g):
 r,k,n=4,384,8;rng=random.Random(6301+bits+PATTERNS.index(pattern)*100)
 x=[]
 for row in range(r):
  for j in range(k):
   if pattern=="cancellation":
    # Large and tiny contributions separated by a W8 window boundary.
    v=(2.0**24 if j%96<32 else 1.0 if j%96<64 else -(2.0**24))
    if row==1:v=-v
    elif row==2:v*=2.0**-40
    elif row==3:v*=2.0**40
    value=raw(v)
   elif pattern=="exponent_gap":
    value=raw((-1 if (j+row)%3==0 else 1)*2.0**rng.choice([-120,-80,-40,-1,0,1,40,80,90])*(1+rng.randrange(1<<23)/(1<<23)))
   elif pattern=="rounding_ties":value=[0x3f800001,0x3f800000,0xbf800000,0x33800000,0x34000000,0x3fffffff,0xbfffffff][(j+row)%7]
   elif pattern=="subnormals":value=[1,0x80000001,0x007fffff,0x00800000,0x80800000,0x80000002,0][(j+row)%7]
   elif pattern=="finite_intermediate_overflow":value=0x7f7fffff if j%64<32 else 0xff7fffff
   else:value=raw(rng.gauss(0,1)*(0.2 if row==1 else 3.0 if row==2 else 1))
   x.append(value)
 weights=[]
 for col in range(n):
  for j in range(k):
   if col==0:w=0
   elif pattern in ("cancellation","finite_intermediate_overflow"):w=1 if col%2 else -1
   else:w=rng.randrange(-(1<<(bits-1)),1<<(bits-1))
   weights.append(w)
 pool=[0x3c00,0xbc00,0x3801,0x3b93,0x3555,0,1,0x0400]
 scales=[(0x3c00 if pattern in ("finite_intermediate_overflow","cancellation") else pool[(i+bits)%len(pool)]) for i in range((k//g)*n)] if g else []
 dst=c.ROOT/f"datasets/stress/{pattern}_W{bits}_G{g}"
 return exact_dataset(dst,x,weights,scales,r,k,n,bits,g,"designed_"+pattern)
def realistic(bits,mode):
 base=Path(f"/mnt/e/Storage/Qwen3MatmulCaptures/Q{bits}_0/R4_K1024_N1024")
 info=json.loads((base/"metadata.json").read_text());r,k,n=info["R"],info["K"],info["N"]
 assert r==4 and k==1024 and n==1024 and info["lumixed_compatible"]
 x=list(struct.unpack("<"+"I"*(r*k),(base/"activations.f32.bin").read_bytes()))
 packed=(base/"weights.lumixed.sint.bin").read_bytes();per=8//bits;mask=(1<<bits)-1
 weights=[]
 for i in range(k*n):
  v=(packed[i//per]>>((i%per)*bits))&mask;weights.append(v-(1<<bits) if v&(1<<(bits-1)) else v)
 g=info["group_size"] if mode=="scaled" else 0
 scales=list(struct.unpack("<"+"H"*((k//g)*n),(base/"scales.fp16.bin").read_bytes())) if g else []
 dst,meta=exact_dataset(c.ROOT/f"datasets/realistic/Q{bits}_0_{mode}",x,weights,scales,r,k,n,bits,g,"native_llama_cpp_capture")
 shutil.copy2(base/"metadata.json",dst/"capture_metadata.json")
 for file in ["validation.json","output.llamacpp.f32.bin"]:
  shutil.copy2(base/file,dst/file)
 meta.update(capture_directory=str(base),capture_metadata_sha256=c.sha(base/"metadata.json"),
  capture_original_input_sha256=c.sha(base/"activations.f32.bin"),
  capture_original_weights_sha256=c.sha(base/"weights.lumixed.sint.bin"),
  source_model_revision=info["model_revision"],llama_cpp_revision=info["llama_cpp_commit"],
  note="Native captured operands; exact mathematical reference recomputed. Unscaled mode deliberately ignores dequantization scales and is not a model-layer output.")
 assert meta["input_sha256"]==meta["capture_original_input_sha256"] and meta["weights_sha256"]==meta["capture_original_weights_sha256"]
 c.save(dst/"metadata.json",meta);return dst,meta
def main():
 p=argparse.ArgumentParser();p.add_argument("--suite",choices=["stress","realistic","all"],default="all")
 a=p.parse_args();config=(8,4,4,8)
 c.save(c.ROOT/"extra_plan.json",dict(configuration=config,stress_patterns=PATTERNS,precisions=[8,4,2],group_sizes=[0,32,64,128],
  stress_shape=[4,384,8],stress_cases=72,realistic_cases=6,realistic_shape=[4,1024,1024],
  overflow_policy="Intentionally test finite exact sums with overflowing rounded intermediates; report all resulting NaN/Inf"))
 for mode in ["unscaled","scaled"]:
  sim,_=build.build(config,mode)
  if a.suite in ("realistic","all"):
   for bits in [8,4,2]:
    dst,meta=realistic(bits,mode);execute(config,mode,bits,"captured_K_V",dst,meta,"realistic",sim)
  if a.suite in ("stress","all"):
   for bits in [8,4,2]:
    for g in ([0] if mode=="unscaled" else [32,64,128]):
     for pattern in PATTERNS:
      dst,meta=stress(bits,pattern,g)
      execute(config,mode,bits,f"{pattern}_G{g}",dst,meta,"stress",sim)
 print("ADDITIONAL EXPERIMENTS FINISHED",flush=True)
if __name__=="__main__":main()
