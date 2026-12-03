import sys
sys.dont_write_bytecode=True
from common import *
from data import REF
from build import build
import random,re

def nan(x):return (x&0x7fffffff)>0x7f800000
def inf(x):return (x&0x7fffffff)==0x7f800000
def expected(x,w,p):
 sign=(x>>31)^int(w<0)
 if nan(x) or (inf(x) and not w):a=0x7fc00000
 elif inf(x):a=(sign<<31)|0x7f800000
 else:
  v=REF.fp_fixed(x,32)*w;a=REF.fixed_to_fp32_bits(v,149) if v else sign<<31
 if nan(a) or nan(p) or (inf(a) and inf(p) and ((a^p)>>31)):return 0x7fc00000
 if inf(a):return a
 if inf(p):return p
 v=REF.fp_fixed(a,32)+REF.fp_fixed(p,32)
 return REF.fixed_to_fp32_bits(v,149) if v else (0x80000000 if a==p==0x80000000 else 0)
def mac_test(c,gen):
 b=c['weight_bits'];d=RAW/'units'/f'W{b}';d.mkdir(parents=True,exist_ok=True)
 key=dict(top_sha256=sha(gen/'FPIntMac.sv'),unit_reference_sha256=sha(E/'units.py'))
 if (d/'complete.json').exists() and json.loads((d/'complete.json').read_text()).get('key')==key:return
 edge=[0,0x80000000,1,0x80000001,0x007fffff,0x00800000,0x3f800001,0x3fffffff,0x7f7fffff,0x7f800000,0xff800000,0x7fc00001,0x7f800001]
 cases=[(x,w,p) for x in edge for w in range(-(1<<(b-1)),1<<(b-1)) for p in edge]
 rng=random.Random(30100+b);cases.extend((rng.getrandbits(32),rng.randrange(-(1<<(b-1)),1<<(b-1)),rng.getrandbits(32)) for _ in range(20000))
 (d/'vectors.txt').write_text(''.join(f'{x:08x} {w&((1<<b)-1):02x} {p:08x} {expected(x,w,p):08x}\n' for x,w,p in cases))
 obj=CACHE/'units'/f'W{b}';obj.mkdir(parents=True,exist_ok=True);cmd([TOOLS/'bin/verilator','--cc','--exe','--build','-j','2','--top-module','FPIntMac','-Wno-fatal','+libext+.sv','-y',gen,gen/'FPIntMac.sv',E/'support/mac_unit.cpp','--Mdir',obj],d/'build.log',ROOT,env())
 cmd([obj/'VFPIntMac',d/'vectors.txt'],d/'verification.log',ROOT,env());assert 'failed=0' in (d/'verification.log').read_text()
 save(d/'complete.json',dict(result='PASS',key=key,cases=len(cases),every_weight=True,specials=True));print('UNIT_PASS',b,len(cases),flush=True)

def bank_test(c,gen):
 b=c['weight_bits'];d=RAW/'units'/f'bankW{b}';d.mkdir(parents=True,exist_ok=True)
 if (d/'complete.json').exists() and json.loads((d/'complete.json').read_text())['bank_sha256']==sha(gen/'ScratchpadBank.sv'):return
 mask=',\n'.join(f'.io_write_mask_{i}(wm[{i}])' for i in range(16))
 sv='''module BankProbe(input clock,reset,we,pw,rv,rr,input[8:0]wa,ra,input[127:0]wd,input[15:0]wm,output ar,ov,output[127:0]rd);
ScratchpadBank bank(.clock(clock),.reset(reset),.io_read_req_valid(rv),.io_read_req_ready(ar),.io_read_req_bits_addr(ra),.io_read_req_bits_fromDMA(1'b0),.io_read_resp_valid(ov),.io_read_resp_ready(rr),.io_read_resp_bits_data(rd),.io_read_resp_bits_fromDMA(),.io_write_valid(we),.io_write_addr(wa),.io_write_data(wd),.io_packed_write(pw),MASK);
endmodule\n'''.replace('MASK',mask)
 (d/'BankProbe.sv').write_text(sv)
 (CACHE/'units'/f'bankW{b}').mkdir(parents=True,exist_ok=True)
 cmd([TOOLS/'bin/verilator','--cc','--exe','--build','-j','2','--top-module','BankProbe','-Wno-fatal','+libext+.sv','-y',gen,d/'BankProbe.sv',gen/'ScratchpadBank.sv',*sorted(gen.glob('*.mems.v')),E/'support/bank_unit.cpp','--Mdir',CACHE/'units'/f'bankW{b}','-CFLAGS',f'-DWBITS={b}'],d/'build.log',ROOT,env())
 cmd([CACHE/'units'/f'bankW{b}'/'VBankProbe'],d/'verification.log',ROOT,env());save(d/'complete.json',dict(result='PASS',bank_sha256=sha(gen/'ScratchpadBank.sv'),stalls=True,type_switching=True,masked_writes=True));print('BANK_PASS',b,flush=True)

def run(c,gen):mac_test(c,gen);bank_test(c,gen)
