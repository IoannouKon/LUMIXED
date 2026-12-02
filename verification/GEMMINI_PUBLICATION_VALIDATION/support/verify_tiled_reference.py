#!/usr/bin/env python3
"""Exact, independent two-level FP32 reference for these captured dyadic inputs.

This supplements, and does not change, the predeclared mathematical-error bound.
Every input is an exact multiple of 2^-12 with magnitude <=1. With DIM<=8 and
signed W8, every product and every PE tile partial is exact in FP32 (integer
magnitude <=8*4096*128 <2^24). Only accumulator additions can round. Model each
ascending K tile's accumulator addition with integer RNE to 24 significant bits.
No HW outputs or measured errors participate in calculating expected values.
"""
import os,sys,struct,json,time
from pathlib import Path
sys.dont_write_bytecode=True
import run_benchmark as b

def rounded_integer(value):
 a=abs(value);shift=a.bit_length()-24
 if shift<=0:return value
 q,rem=divmod(a,1<<shift);half=1<<(shift-1)
 if rem>half or (rem==half and q&1):q+=1
 return (-1 if value<0 else 1)*(q<<shift)

def main():
 os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2]);os.nice(10)
 ref=b.refmodule();rows=[];quantum=1<<(149-12)
 for file in sorted((b.OUT/'logs').glob('*/*/result.json')):
  folder=file.parent;r=json.loads(file.read_text());k=r['K'];n=r['N'];dim=int(r['configuration'].split('_')[-1].split('x')[0])
  fixed=[ref.fp_fixed(v[0],32) for v in struct.iter_unpack('<I',(folder/'x.bin').read_bytes())]
  assert all(x%quantum==0 for x in fixed),'Reference specializes to exactly dyadic captured fixtures'
  x=[v//quantum for v in fixed];w=[v if v<128 else v-256 for v in (folder/'w.bin').read_bytes()]
  assert max(map(abs,x))<=4096 and dim<=8 and k%dim==0
  assert dim*max(map(abs,x))*128 <1<<24,'All products/PE intermediates must be exact'
  assert k*max(map(abs,x))*128 <1<<31,'No overflow in these fixtures'
  expected=[];start=time.monotonic()
  for rr in range(4):
   xx=x[rr*k:(rr+1)*k]
   for c in range(n):
    terms=[xx[i]*w[i*n+c] for i in range(k)];acc=0
    for base in range(0,k,dim):acc=rounded_integer(acc+sum(terms[base:base+dim]))
    expected.append(ref.fixed_to_fp32_bits(acc,12))
  payload=struct.pack('<'+'I'*len(expected),*expected);(folder/'tiled_fp32_reference.bin').write_bytes(payload)
  got=[v[0] for v in struct.iter_unpack('<I',(folder/'output.bin').read_bytes())]
  mismatches=[dict(index=i,expected=f'{e:08x}',actual=f'{g:08x}') for i,(e,g) in enumerate(zip(expected,got)) if e!=g]
  row=dict(configuration=r['configuration'],projection=r['projection'],elements=len(expected),exact_tiled_fp32_matches=len(expected)-len(mismatches),mismatches=len(mismatches),result='PASS' if not mismatches else 'FAIL',reference_sha256=b.sha(folder/'tiled_fp32_reference.bin'),seconds=round(time.monotonic()-start,3))
  b.save(folder/'tiled_reference_verification.json',dict(summary=row,mismatches=mismatches,method=__doc__))
  rows.append(row);print(row,flush=True)
 b.csvout(b.OUT/'fp32_accumulation_verification.csv',rows)
 b.save(b.OUT/'fp32_accumulation_verification.json',dict(tests=len(rows),elements=sum(r['elements'] for r in rows),exact_matches=sum(r['exact_tiled_fp32_matches'] for r in rows),mismatches=sum(r['mismatches'] for r in rows),result='PASS' if len(rows)==10 and all(r['result']=='PASS' for r in rows) else 'FAIL',method=__doc__))
if __name__=='__main__':main()
