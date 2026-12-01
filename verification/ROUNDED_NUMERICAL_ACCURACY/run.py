#!/usr/bin/env python3
import argparse,csv,json,shutil,struct,subprocess,time,re,gzip,os
from pathlib import Path
import common as c
import build
from data import archived,exact_dataset,link,SHAPES
from reference import Vectors,verify_rounded_log
from metrics import metrics,np
def host_replay():
 target=c.ROOT/"cache/replay"
 source=c.ROOT/"replay.cpp"
 if not target.exists() or target.stat().st_mtime<source.stat().st_mtime:
  c.run(["g++","-O2","-std=c++17","-fno-fast-math","-ffp-contract=off","-frounding-math",source,"-lm","-o",target],c.ROOT,c.ROOT/"cache/replay_compile.log")
 return target
def table():
 rows=[]
 for p in sorted((c.ROOT/"runs").glob("*/*/result.json")):
  item=json.loads(p.read_text());meta=item.get("metadata",{})
  flat={k:item.get(k) for k in ["suite","case","B","RF","YS","DMA_ID","mode","precision","result","simulator_exit"]}
  flat.update({k:meta.get(k) for k in ["R","K","N","G","input_sha256","weights_sha256","scales_sha256","expected_sha256"]})
  flat.update(item.get("metrics",{}));flat.update(item.get("arithmetic",{}))
  flat["output_sha256"]=item.get("output_sha256")
  flat["strict_exact_diagnostic"]=item.get("exact_diagnostic",{}).get("result")
  flat["error"]=item.get("error")
  rows.append(flat)
 if rows:
  fields=list(dict.fromkeys(k for row in rows for k in row))
  with (c.ROOT/"summary.csv").open("w") as f:
   w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 return rows
def execute(config,mode,bits,case,dataset,meta,suite="main",sim=None):
 b,rf,ys,ids=config
 design=f"B{b}_RF{rf}_YS{ys}_ID{ids}_{mode}"
 folder=c.ROOT/"runs"/suite/f"{design}_W{bits}_{case}";folder.mkdir(parents=True,exist_ok=True)
 if sim is None:sim,_=build.build(config,mode)
 key=dict(config=config,mode=mode,bits=bits,case=case,metadata=meta,sim=c.sha(sim),
  harness=c.sha(c.ROOT/"cache/harness/harness.c"),policy=c.sha(c.ROOT/"POLICY.json"),replay=c.sha(host_replay()),runner=c.sha(Path(__file__)))
 done=folder/"result.json"
 if done.exists():
  old=json.loads(done.read_text())
  if old.get("cache_key")==json.loads(json.dumps(key)) and old.get("result")=="COMPLETE":return old
 row=dict(suite=suite,case=case,B=b,RF=rf,YS=ys,DMA_ID=ids,mode=mode,precision=bits,metadata=meta,result="FAILED",cache_key=key)
 c.save(folder/"configuration.json",dict(config=list(config),mode=mode,ROUNDED_ACCUMULATION=True,GROUP_SCALE_YS=ys,capacities=[4,3072,3072],**meta))
 print("RUN",suite,design,f"W{bits}",case,flush=True)
 try:
  r,k,n=meta["R"],meta["K"],meta["N"];g=meta["G"]
  for file in ["input.bin","weights.bin","expected.bin"]+(["scales.bin"] if mode=="scaled" else []):link(dataset/file,folder/file)
  for file in ["harness.c","lumixed_api.h","lumixed_rocc.h","rocc.h"]:shutil.copy2(c.ROOT/"cache/harness"/file,folder/file)
  entries=[("bench_x","input.bin"),("bench_w","weights.bin")]+([("bench_scales","scales.bin")] if g else [])
  assembly=['.section .rodata.vectors,"a",@progbits']
  for label,file in entries:assembly+=['.balign 8',f'.global {label}',f'{label}:',f'.incbin "{file}"']
  assembly+=['.section .note.GNU-stack,"",@progbits'];(folder/"vectors.S").write_text("\n".join(assembly)+"\n")
  runtime=c.ROOT.parent/"MIXED_WIDTH_V1/cache/runtime13"
  gcc=c.ROOT.parent/"MIXED_WIDTH_V1/cache/gcc13/riscv-tools/bin/riscv64-unknown-elf-gcc"
  defines=dict(RIN_MAX=r,CIN_MAX=k,COUT_MAX=n,W_BITS=bits,banks_per_row=b,parallel_rows=ys,table_capacity_factor=rf,LUMIXED_GROUP_SCALE_MODE=2 if g else 0)
  if g:defines["GROUP_SIZE"]=g
  cmd=[gcc,"-O2","-march=rv64imac_zicsr_zifencei","-mabi=lp64","-mcmodel=medany","-ffunction-sections","-fdata-sections",
   "-fno-builtin-printf","-fno-common",*[f"-D{key}={value}" for key,value in defines.items()],
   f"-I{runtime.parent}/include","-nostdlib","-static","harness.c","vectors.S","-Wl,--gc-sections",f"-Wl,-T,{runtime}/htif.ld",
   "-Wl,--start-group",runtime/"libc.a",runtime/"libgloss_htif.a",runtime/"libgcc_soft.a","-lgcc","-Wl,--end-group","-o","test.riscv"]
  c.run(cmd,folder,folder/"compile.log")
  cmd=[sim,"+permissive","+max-cycles=1000000000",f"+loadmem={folder}/test.riscv","+permissive-off",folder/"test.riscv"]
  c.save(folder/"simulation.command.json",list(map(str,cmd)))
  env=c.environment();trace=folder/"retirement.bin";env["LUMIXED_TRACE_PATH"]=str(trace)
  started=time.monotonic()
  with (folder/"verilator.raw.log").open("wb") as log:
   p=subprocess.run(list(map(str,cmd)),cwd=folder,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=10800)
  row["wall_seconds"]=time.monotonic()-started;row["simulator_exit"]=p.returncode
  if p.returncode:raise RuntimeError("Simulator failed: "+(folder/"verilator.raw.log").read_bytes()[-1500:].decode(errors="replace"))
  raw=(folder/"verilator.raw.log").read_bytes();marker=f"BENCH_BINARY {r*n*4}\n".encode();idx=raw.find(marker)
  if idx<0 or b"BENCH_GUARDS PASS" not in raw:raise RuntimeError("Incomplete output or damaged guards")
  idx+=len(marker);payload=raw[idx:idx+r*n*4]
  if not raw[idx+r*n*4:].startswith(b"\nBENCH_END\n"):raise RuntimeError("Truncated output payload")
  (folder/"output.bin").write_bytes(payload);row["output_sha256"]=c.sha(folder/"output.bin")
  if not trace.exists() or trace.stat().st_size%28:raise RuntimeError("Missing/truncated retirement trace")
  replay_cmd=[host_replay(),trace,folder/"retirement_reference.bin",r,n,int(bool(g))]
  c.save(folder/"replay.command.json",list(map(str,replay_cmd)))
  with (folder/"replay.log").open("wb") as log, (folder/"replay_errors.log").open("wb") as errors:
   replay=subprocess.run(list(map(str,replay_cmd)),cwd=folder,env=c.environment(),stdout=log,stderr=errors)
  row["arithmetic"]=json.loads((folder/"replay.log").read_text())
  if replay.returncode:raise RuntimeError(f"Rounded arithmetic replay failed: exit {replay.returncode}")
  # Final reference state must also match the exported SRAM output (NaN payload separate).
  final=np.fromfile(folder/"retirement_reference.bin",dtype="<u4");actual=np.fromfile(folder/"output.bin",dtype="<u4")
  mismatch=(final!=actual)&~((final.view("<f4")!=final.view("<f4"))&(actual.view("<f4")!=actual.view("<f4")))
  row["arithmetic"]["final_retirement_output_mismatches"]=int(mismatch.sum())
  if mismatch.any():raise RuntimeError("Retirement replay/output mismatch")
  text=["NUMERICAL_CHECK=HOST_REQUIRED"]
  for i,v in enumerate(actual):text.append(f"LUMIXED_OUTPUT 0 {i//n} {i%n} {int(v):08x}")
  (folder/"rounded_outputs.log").write_text("\n".join(text)+"\n")
  expected=list(struct.unpack("<"+"I"*(r*n),(folder/"expected.bin").read_bytes()))
  vectors=Vectors(inputs=[],packed_weights=[],expected=expected,scales=[],fp_activations=True,group_scale_mode=2 if g else 0,group_size=g or 64,rounded_accumulation=True)
  row["exact_diagnostic"]=verify_rounded_log(folder/"rounded_outputs.log",vectors,r,n,atol=0.0,rtol=0.0)
  row["metrics"],outliers=metrics(folder/"output.bin",folder/"expected.bin")
  c.save(folder/"outliers.json",outliers)
  # Retain all raw retirement records losslessly, without duplicated uncompressed traces.
  with trace.open("rb") as src,gzip.open(folder/"retirement.bin.gz","wb",compresslevel=1) as dst:shutil.copyfileobj(src,dst)
  trace.unlink()
  row["retirement_trace_sha256"]=c.sha(folder/"retirement.bin.gz")
  c.save(folder/"input_hashes.json",{x:meta.get(x) for x in ["input_sha256","weights_sha256","scales_sha256","expected_sha256"]})
  row["result"]="COMPLETE"
 except Exception as e:
  row["error"]=str(e)
 c.save(done,row);table()
 print(row["result"],"bits",row.get("metrics",{}).get("bit_exact_percent"),"arith_bad",row.get("arithmetic",{}).get("arithmetic_bit_mismatches"),row.get("error",""),flush=True)
 return row
def smoke(config,mode,sim):
 bits=8;r,k,n=4,64,8;g=32 if mode=="scaled" else 0
 import random
 rng=random.Random(101)
 x=[struct.unpack("<I",struct.pack("<f",rng.uniform(-2,2)))[0] for _ in range(r*k)]
 w=[rng.randrange(-128,128) for _ in range(k*n)];sc=[0x3b91,0xbb27,1,0x8001,0,0x8000,0x7bff,0x0400]*(k//32) if g else []
 dst,meta=exact_dataset(c.ROOT/f"datasets/smoke/{mode}",x,w,sc,r,k,n,bits,g,"smoke")
 row=execute(config,mode,bits,"initial",dst,meta,"smoke",sim)
 if row["result"]!="COMPLETE":raise RuntimeError(row["error"])
def main():
 p=argparse.ArgumentParser();p.add_argument("--smoke-only",action="store_true");p.add_argument("--config",nargs=4,type=int)
 p.add_argument("--mode",choices=["scaled","unscaled"]);p.add_argument("--cases",nargs="+")
 a=p.parse_args()
 for config in ([tuple(a.config)] if a.config else build.CONFIGS):
  for mode in ([a.mode] if a.mode else ["unscaled","scaled"]):
   sim,_=build.build(config,mode);smoke(config,mode,sim)
   if a.smoke_only:continue
   for bits in (8,4,2):
    for shape in SHAPES:
     if a.cases and shape[0] not in a.cases:continue
     dataset,meta=archived(config,mode,bits,shape)
     execute(config,mode,bits,shape[0],dataset,meta,"main",sim)
 print("REQUESTED RUNS FINISHED",flush=True)
if __name__=="__main__":main()
