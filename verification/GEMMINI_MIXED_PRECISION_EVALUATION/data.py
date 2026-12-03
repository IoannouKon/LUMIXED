import sys
sys.dont_write_bytecode=True
from common import *
import csv,importlib.util,struct,random
import numpy as np
SHAPES=[('Q',1024,2048,28),('K_V',1024,1024,56),('O',2048,1024,28),('GATE_UP',1024,3072,56),('DOWN',3072,1024,28)]
def refmodule():
 p=L/'software/tests/src/prepare_test_vectors.py';spec=importlib.util.spec_from_file_location('reference_math',p);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);return m
REF=refmodule()
def pack(w,b):
 mask=(1<<b)-1;g=8//b;r,n=w.shape;c=np.pad(w.astype(np.int64)&mask,((0,0),(0,(-n)%g)))
 return np.sum(c.reshape(r,-1,g)<<np.arange(g)*b,axis=2).astype(np.uint8).tobytes()
def unpack(blob,k,n,b):
 g=8//b;raw=np.frombuffer(blob,np.uint8).reshape(k,-1);q=((raw[:,:,None]>>np.arange(g)*b)&((1<<b)-1)).reshape(k,-1)[:,:n].astype(np.int64);return np.where(q>=(1<<(b-1)),q-(1<<b),q).astype(np.int8)
def fixture(bits,name,k,n,smoke=False):
 d=CACHE/'fixtures'/f'W{bits}_{name}';d.mkdir(parents=True,exist_ok=True)
 if smoke:
  rng=random.Random(3100+bits+k+n)
  if name=='fp32_precision':xb=struct.pack('<4I',0x3f800001,1,0x007fffff,0xbf800001)
  else:xb=b''.join(struct.pack('<f',rng.randrange(-4096,4097)/4096) for _ in range(4*k))
  # Include every representable low-bit value, zeros and the negative minimum.
  w=np.array([i%(1<<bits)-(1<<(bits-1)) for i in range(k*n)],np.int8).reshape(k,n)
 else:
  old=ORIGINAL/f'generators/LUMIXED/software/QWEN_VERIFY/cache/synthetic_qwen_shapes_R4/Q{bits}_0/R4_K{k}_N{n}'
  xb=(old/'activations.f32.bin').read_bytes();col=(old/'weights.lumixed.sint.bin').read_bytes();g=8//bits
  codes=((np.frombuffer(col,np.uint8)[:,None]>>np.arange(g)*bits)&((1<<bits)-1)).reshape(-1)[:k*n].astype(np.int64)
  w=np.where(codes>=(1<<(bits-1)),codes-(1<<bits),codes).astype(np.int8).reshape(n,k).T.copy()
  records=list(csv.DictReader((ROOT/'references/publication-cycle-validation/verification/PUBLICATION_CYCLE_VALIDATION/rounded_publication_cycles.csv').open()))
  records+=[*csv.DictReader((ROOT/'references/id16-publication-evaluation/verification/ID16_PUBLICATION_EVALUATION/id16_projection_cycles.csv').open())]
  matched=[r for r in records if int(r['W'])==bits and int(r['K'])==k and int(r['N'])==n and r['scaling']=='OFF'];assert matched
  assert all(r['input_sha256']==hashlib.sha256(xb).hexdigest() and r['weights_sha256']==hashlib.sha256(col).hexdigest() for r in matched)
  (d/'lumixed_column_packed.bin').write_bytes(col)
 wb=pack(w,bits);assert np.array_equal(unpack(wb,k,n,bits),w)
 (d/'x.bin').write_bytes(xb);(d/'w.bin').write_bytes(wb);(d/'logical_w.int8.bin').write_bytes(w.tobytes())
 save(d/'metadata.json',dict(bits=bits,R=4,K=k,N=n,input_sha256=sha(d/'x.bin'),canonical_logical_weight_sha256=sha(d/'logical_w.int8.bin'),gemmini_packed_sha256=sha(d/'w.bin'),packed_weight_bytes=len(wb),logical_weight_bits=k*n*bits,row_padding_bits=k*((n*bits+7)//8*8-n*bits),synthetic=True,identical_to_lumixed=not smoke))
 return d

def reference(xb,wb,k,n,dim,bits):
 x=[REF.fp_fixed(v[0],32) for v in struct.iter_unpack('<I',xb)];w=unpack(wb,k,n,bits);r=len(x)//k
 if k==1:
  expected=[REF.fixed_to_fp32_bits(x[rr]*int(w[0,c]),149) for rr in range(r) for c in range(n)]
  return struct.pack('<'+'I'*len(expected),*expected)
 quantum=1<<(149-12);assert all(v%quantum==0 for v in x);xx=np.array([v//quantum for v in x],np.int64).reshape(r,k);assert np.max(np.abs(xx))<=4096
 acc=np.zeros((r,n),np.int64)
 for start in range(0,k,dim):
  acc+=xx[:,start:start+dim]@w[start:start+dim,:].astype(np.int64)
  a=np.abs(acc);sh=np.maximum(0,np.floor(np.log2(np.maximum(a,1))).astype(np.int64)+1-24);q=a>>sh;rem=a-(q<<sh);half=np.where(sh>0,1<<np.maximum(0,sh-1),0);inc=(sh>0)&((rem>half)|((rem==half)&((q&1)!=0)));acc=np.where(acc<0,-1,1)*((q+inc.astype(np.int64))<<sh)
 return struct.pack('<'+'I'*acc.size,*[REF.fixed_to_fp32_bits(int(v),12) for v in acc.flat])

def firmware(c,name,k,n,smoke=False):
 f=fixture(c['weight_bits'],name,k,n,smoke);d=CACHE/'firmware'/f'{c["array"]}_W{c["weight_bits"]}_{name}';d.mkdir(parents=True,exist_ok=True)
 wanted=dict(data=sha(f/'x.bin')+sha(f/'w.bin'),support={str(p.relative_to(E)):sha(p) for p in (E/'support').iterdir() if p.is_file()},array=c['array'])
 if (d/'complete.json').exists() and json.loads((d/'complete.json').read_text())['key']==wanted and sha(d/'test.riscv')==json.loads((d/'complete.json').read_text())['sha256']:return d
 for p in ['x.bin','w.bin']:shutil.copy2(f/p,d/p)
 for p in (E/'support').iterdir():
  if p.is_file():shutil.copy2(p,d/p.name)
 (d/'rocc-software/src').mkdir(parents=True,exist_ok=True);shutil.copy2(E/'support/xcustom.h',d/'rocc-software/src/xcustom.h');(d/'include').mkdir(exist_ok=True)
 dim=c['array'];params=f'#include <stdint.h>\n#define XCUSTOM_ACC 3\n#define GEMMINI_FP_INT 1\n#define GEMMINI_WEIGHT_BITS {c["weight_bits"]}\n#define DIM {dim}\n#define BANK_NUM 4\n#define BANK_ROWS {32768//(4*dim*4)}\n#define ACC_ROWS {4096//(dim*4)}\n#define MAX_BYTES 64\n'
 (d/'include/gemmini_params.h').write_text(params)
 (d/'vectors.S').write_text('.section .rodata.vectors,"a",@progbits\n.balign 64\n.global inputs\ninputs:\n.incbin "x.bin"\n.balign 64\n'+('.zero 3\n' if smoke and name=='partial_tail' else '')+'.global weights\nweights:\n.incbin "w.bin"\n')
 args=[TOOLS/'riscv-tools/bin/riscv64-unknown-elf-gcc','-O2','-march=rv64imac_zicsr_zifencei','-mabi=lp64','-mcmodel=medany','-ffreestanding','-fno-builtin','-fno-common','-nostdlib',f'-DR=4',f'-DK={k}',f'-DN={n}','-Wl,-T,link.ld','harness.c','baremetal.c','start.S','vectors.S','-o','test.riscv']
 cmd(args,d/'compile.log',d,env());save(d/'complete.json',dict(key=wanted,sha256=sha(d/'test.riscv')));return d
