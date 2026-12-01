import json,struct,tarfile,shutil,random
from pathlib import Path
import common as c
from reference import fp_fixed,fp16_fixed24,fixed_to_fp32_bits
SHAPES=[("Q",1024,2048),("K_V",1024,1024),("O",2048,1024),("GATE_UP",1024,3072),("DOWN",3072,1024)]
def link(src,dst):
 if dst.exists():return
 try:dst.hardlink_to(src)
 except OSError:shutil.copy2(src,dst)
def archived(config,mode,bits,shape):
 name,k,n=shape;b,rf,ys,ids=config
 design=f"B{b}_RF{rf}_YS{ys}_ID{ids}_R4"
 archive=c.LMX/f"verification/QWEN_RESULTS_{'GROUP_SCALED' if mode=='scaled' else 'UNSCALED'}/logs/{design}/evidence.tar.gz"
 with tarfile.open(archive) as f:
  base=json.load(f.extractfile(f"W{bits}_{name}/result.json"))
  expected=f.extractfile(f"W{bits}_{name}/expected.bin").read()
 assert base["R"]==4 and base["K"]==k and base["N"]==n and base["weight_bits"]==bits and base["mode"]==mode
 dst=c.ROOT/f"datasets/main/W{bits}_{name}_{mode}";dst.mkdir(parents=True,exist_ok=True)
 source=c.ROOT.parent/f"MIXED_WIDTH_V1/cache/data/Q{bits}_0/R4_K{k}_N{n}"
 for src,out,key in [("activations.f32.bin","input.bin","input_sha256"),("weights.lumixed.sint.bin","weights.bin","weights_sha256")]:
  assert c.sha(source/src)==base[key],(design,bits,name,key)
  link(source/src,dst/out)
 assert __import__("hashlib").sha256(expected).hexdigest()==base["expected_sha256"]
 p=dst/"expected.bin"
 if p.exists():assert p.read_bytes()==expected
 else:p.write_bytes(expected)
 g=(64 if bits==2 else 32) if mode=="scaled" else 0
 if mode=="scaled":
  raw=(source/"scales.fp16.bin").read_bytes();p=dst/"scales.bin"
  raw+=bytes((-len(raw))%8)
  if p.exists():assert p.read_bytes()==raw
  else:p.write_bytes(raw)
  assert c.sha(p)==base["scales_sha256"]
 meta=dict(source_kind="archived_synthetic_qwen_shape",R=4,K=k,N=n,W_BITS=bits,G=g,
  reference_archive=str(archive.relative_to(c.CY)),reference_member=f"W{bits}_{name}/expected.bin",
  reference_provenance="Matching R/K/N, B/RF/YS/ID8, FP32 format, deferred/off contract and byte-identical inputs/scales; exact single-round arithmetic",
  input_sha256=c.sha(dst/"input.bin"),weights_sha256=c.sha(dst/"weights.bin"),expected_sha256=c.sha(dst/"expected.bin"),
  scales_sha256=c.sha(dst/"scales.bin") if mode=="scaled" else None)
 c.save(dst/"metadata.json",meta)
 return dst,meta
def exact_dataset(dst,x,weights,scales,r,k,n,bits,g,source):
 dst.mkdir(parents=True,exist_ok=True)
 packed=bytearray(k*n*bits//8)
 for idx,w in enumerate(weights):packed[idx*bits//8]|=(w&((1<<bits)-1))<<((idx*bits)%8)
 acts=[fp_fixed(v,32) for v in x];expected=[]
 for row in range(r):
  for col in range(n):
   if not g:total=sum(acts[row*k+j]*weights[col*k+j] for j in range(k));fraction=149
   else:
    total=sum(sum(acts[row*k+j]*weights[col*k+j] for j in range(begin,min(begin+g,k)))*fp16_fixed24(scales[(begin//g)*n+col]) for begin in range(0,k,g));fraction=173
   expected.append(fixed_to_fp32_bits(total,fraction))
 for file,data in [("input.bin",struct.pack("<"+"I"*len(x),*x)),("weights.bin",packed),
                   ("expected.bin",struct.pack("<"+"I"*len(expected),*expected))]:
  (dst/file).write_bytes(data)
 if g:
  raw=struct.pack("<"+"H"*len(scales),*scales);(dst/"scales.bin").write_bytes(raw+bytes((-len(raw))%8))
 meta=dict(source_kind=source,R=r,K=k,N=n,W_BITS=bits,G=g,
  reference_provenance="Independent exact arbitrary-precision group sums and final IEEE FP32 RNE")
 for file,key in [("input.bin","input_sha256"),("weights.bin","weights_sha256"),("expected.bin","expected_sha256")]:
  meta[key]=c.sha(dst/file)
 meta["scales_sha256"]=c.sha(dst/"scales.bin") if g else None
 c.save(dst/"metadata.json",meta);return dst,meta
