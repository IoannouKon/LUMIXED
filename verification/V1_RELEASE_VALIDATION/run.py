#!/usr/bin/env python3
from common import *
from build import *
import struct,importlib.util,collections,csv,traceback

def reference_module():
 p=L/'software/tests/src/prepare_test_vectors.py';s=importlib.util.spec_from_file_location('release_exact',p);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m);return m
REF=reference_module()
def data(mode):
 scaled=mode.startswith('On');r,k,n=3,2081,5;root=R/'raw'/mode;root.mkdir(exist_ok=True)
 for bits in [8,4,2]:
  d=root/f'W{bits}';d.mkdir(exist_ok=True);g=({8:32,4:64,2:128}[bits] if scaled else 0)
  palette=[0x3f800001,0xbf800001,0x3f000000,0x33800000,0x3f800000,0xbf800000,0x00800000,0x80000001,0x3fffffff,0xbfffffff]
  x=[palette[(i+3*y)%len(palette)] for y in range(r) for i in range(k)]
  values=[-(1<<(bits-1)),(1<<(bits-1))-1,-1,0,1]
  w=[values[(i*3+c)%len(values)] for c in range(n) for i in range(k)]
  packed=bytearray((k*n*bits+7)//8)
  for i,q in enumerate(w):packed[i*bits//8]|=(q&((1<<bits)-1))<<((i*bits)%8)
  assert all(((packed[i*bits//8]>>((i*bits)%8))&((1<<bits)-1))==v% (1<<bits) for i,v in enumerate(w))
  scales=[([0x3c00,0xbc00,0x3801,0x3555,0xb801,0x0400,0x8001][(grp+c)%7]) for grp in range((k+max(g,1)-1)//max(g,1)) for c in range(n)] if g else []
  q=[w[c*k:(c+1)*k] for c in range(n)]
  expected=REF.grouped_matmul(x,q,scales,r,k,n,g,32) if g else REF.fp_matmul(x,q,r,k,n,32)
  for name,blob in [('input.bin',struct.pack('<'+'I'*len(x),*x)),('weights.bin',packed),('expected.bin',struct.pack('<'+'I'*len(expected),*expected)),('scales.bin',struct.pack('<'+'H'*len(scales),*scales))]:(d/name).write_bytes(blob)
  save(d/'metadata.json',dict(mode=mode,R=r,K=k,N=n,W=bits,G=g,B=8,RF=4,YS=4,ID=8,window=32*(1<<(8-bits)),window_count=(k+32*(1<<(8-bits))-1)//(32*(1<<(8-bits))),signed_min=min(w),signed_max=max(w),partial_rows=True,partial_columns=True,hashes={name:sha(d/name) for name in ['input.bin','weights.bin','expected.bin','scales.bin']},synthetic=True))
 return root

def partials(d):
 meta=json.loads((d/'metadata.json').read_text());r,k,n,b,g=[meta[v] for v in ['R','K','N','W','G']];actual=list(struct.iter_unpack('<7I',(d/'retirement.bin').read_bytes()));expected=[]
 x=[REF.fp_fixed(v[0],32) for v in struct.iter_unpack('<I',(d/'input.bin').read_bytes())];p=(d/'weights.bin').read_bytes();w=[((p[i*b//8]>>((i*b)%8))&((1<<b)-1)) for i in range(k*n)];w=[v-(1<<b) if v&(1<<(b-1)) else v for v in w]
 sc=[v[0] for v in struct.iter_unpack('<H',(d/'scales.bin').read_bytes())]
 sc32=[REF.fixed_to_fp32_bits(REF.fp16_fixed24(v),24) for v in sc]
 def append(indices,first,group):
  for y in range(r):
   for col in range(n):expected.append((y,col,first,REF.fixed_to_fp32_bits(sum(x[y*k+i]*w[col*k+i] for i in indices),149),sc32[group*n+col] if g else 0x3f800000))
 if g:expected.extend((y,c,1,0,0) for y in range(r) for c in range(n))
 capacity=4*(1<<(8-b));window=8*capacity;first=1
 for begin in range(0,k,window):
  size=min(window,k-begin);span=min(capacity,(size+7)//8)
  if not g:
   for pos in range(span):append([begin+bank*span+pos for bank in range(8) if bank*span+pos<size],first,None);first=0
  else:
   for bank in range(8):
    start=begin+bank*span;end=min(begin+size,start+span)
    while start<end:
     stop=min(end,(start//g+1)*g);append(list(range(start,stop)),0,start//g);start=stop
 got=[(a,b,c,delta,(0 if c else scale) if g else 0x3f800000) for a,b,c,delta,scale,v,cycle in actual]
 assert collections.Counter(got)==collections.Counter(expected),'Independent subtotal/scale multiset mismatch'
 return dict(result='PASS',observed_records=len(actual),expected_records=len(expected),reference='arbitrary precision subtotal RNE and independent FP16 widening; per-output multiset, then observed-order replay')

def validate(mode):
 rows=[]
 for b in [8,4,2]:
  d=R/'raw'/mode/f'W{b}';meta=json.loads((d/'metadata.json').read_text());runrow=json.loads((d/'execution.json').read_text());a=(d/'output.bin').read_bytes();assert len(a)==60
  if 'Rounded' in mode:
   check=partials(d);save(d/'subtotal_check.json',check)
   run([C/'replay',d/'retirement.bin',d/'replayed.bin','3','5',int(mode.startswith('On'))],d/'replay.log')
   expected=(d/'replayed.bin').read_bytes();ref_kind='observed-order RNE add/FMA replay + independently verified subtotal/scale multiset'
  else:expected=(d/'expected.bin').read_bytes();ref_kind='exact arbitrary-precision sum/scaling with one final FP32 RNE'
  mismatches=sum(x!=y for x,y in zip(struct.iter_unpack('<I',a),struct.iter_unpack('<I',expected)));assert mismatches==0,f'{mode} W{b}: {mismatches} mismatches'
  exact=(d/'expected.bin').read_bytes();row=dict(mode=mode,W=b,G=meta['G'],R=3,K=2081,N=5,result='PASS',elements=15,bit_mismatches=mismatches,exact_math_bit_matches=sum(x==y for x,y in zip(struct.iter_unpack('<I',a),struct.iter_unpack('<I',exact))),reference=ref_kind,**{k:v for k,v in runrow.items() if k not in ['W','G','result']},output_sha256=sha(d/'output.bin'),input_hashes=meta['hashes'])
  save(d/'result.json',row);rows.append(row);print(mode,b,'PASS',flush=True)
 return rows

def main():
 os.sched_setaffinity(0,{6,18});os.nice(10);j=jars();probe(j)
 run([T/'bin/x86_64-conda-linux-gnu-g++','-O2','-std=c++17','-fno-fast-math','-ffp-contract=off','-frounding-math',E/'replay.cpp','-lm','-o',C/'replay'],R/'logs/replay_compile.log')
 results=[];equiv={}
 for mode in MODES:
  save(E/'status.json',dict(phase='RTL_AND_VERILATOR',mode=mode,pid=os.getpid()))
  baseline=generate(j['original'],mode,'original');release=generate(j['release'],mode,'release');eq=compare(baseline,release);equiv[mode]=eq;save(E/'supported_rtl_equivalence.json',equiv);assert eq['result']=='PASS',eq
  root=data(mode);sim=build(release,mode)
  run([sim,root,int(mode.startswith('On'))],root/'verilator.log',timeout=1200)
  results.extend(validate(mode));save(E/'gemm_results.json',results)
 save(E/'status.json',dict(phase='TESTS_COMPLETE',passed=len(results),pid=os.getpid()))
if __name__=='__main__':
 try:main()
 except Exception as ex:save(E/'failure.json',dict(error=str(ex),traceback=traceback.format_exc()));raise
