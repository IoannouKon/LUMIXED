#!/usr/bin/env python3
"""Independently reconstruct all rounded subtotals/fragments from operand bytes.
Actual retirement order is checked by replay.cpp; this checks its incoming
rounded delta/scale multiset per output, without inferring RR arbitration.
"""
import csv,json,gzip,struct,math
from pathlib import Path
import common as c
from metrics import np
from reference import fp_fixed,fixed_to_fp32_bits
def verify(folder):
 row=json.loads((folder/"result.json").read_text());meta=row["metadata"]
 r,k,n,bits,g=meta["R"],meta["K"],meta["N"],row["precision"],meta["G"]
 b,rf=row["B"],row["RF"];capacity=rf*(1<<(8-bits));window=b*capacity
 with gzip.open(folder/"retirement.bin.gz","rb") as f:actual=np.frombuffer(f.read(),dtype="<u4").reshape(-1,7)[:,:5].copy()
 # Actual scale is irrelevant on scaled initialization descriptors and on all unscaled updates.
 if g:actual[actual[:,2]!=0,4]=0
 else:actual[:,4]=0x3f800000
 source=np.fromfile(folder/"input.bin",dtype="<u4").reshape(r,k)
 packed=np.fromfile(folder/"weights.bin",dtype=np.uint8)
 w=np.empty(k*n,dtype=np.int64);mask=(1<<bits)-1
 for pos in range(8//bits):
  vals=((packed>>(pos*bits))&mask).astype(np.int64);vals=np.where(vals&(1<<(bits-1)),vals-(1<<bits),vals)
  w[pos::8//bits]=vals
 w=w.reshape(n,k)
 scales=np.fromfile(folder/"scales.bin",dtype="<u2").reshape(-1,n) if g else None
 if g:scale32=scales.view("<f2").astype("<f4").view("<u4")
 f=source.view("<f4").astype(np.float64)
 lattice=np.isfinite(f).all() and np.all(f*4096==np.rint(f*4096)) and np.max(np.abs(f*4096))<=4096
 if lattice:x=np.rint(f*4096).astype(np.int64)
 else:x=[[fp_fixed(int(v),32) for v in values] for values in source]
 expected=[]
 def append(indices,first,group):
  if lattice:
   # Every multiply and reduction is exact in signed int64; values <= B*4096*128.
   subtotal=(x[:,indices,None]*w[:,indices].T[None,:,:]).sum(axis=1)
   assert np.max(np.abs(subtotal)) < (1<<53)
   delta=(subtotal.astype(np.float64)/4096.0).astype("<f4").view("<u4")
  else:
   delta=np.array([[fixed_to_fp32_bits(sum(x[y][j]*int(w[col,j]) for j in indices),149) for col in range(n)] for y in range(r)],dtype="<u4")
  rec=np.empty((r*n,5),dtype="<u4")
  rec[:,0]=np.repeat(np.arange(r,dtype=np.uint32),n);rec[:,1]=np.tile(np.arange(n,dtype=np.uint32),r)
  rec[:,2]=first;rec[:,3]=delta.ravel()
  rec[:,4]=np.tile(scale32[group],r) if g else 0x3f800000
  expected.append(rec)
 if g:
  rec=np.zeros((r*n,5),dtype="<u4");rec[:,0]=np.repeat(np.arange(r,dtype=np.uint32),n);rec[:,1]=np.tile(np.arange(n,dtype=np.uint32),r);rec[:,2]=1;expected.append(rec)
 first=True
 for begin in range(0,k,window):
  size=min(window,k-begin);span=min(capacity,(size+b-1)//b)
  if not g:
   for position in range(span):
    indices=[begin+bank*span+position for bank in range(b) if bank*span+position<size]
    append(indices,int(first),None);first=False
  else:
   for bank in range(b):
    start=begin+bank*span;end=min(begin+size,start+span)
    while start<end:
     stop=min(end,(start//g+1)*g)
     append(list(range(start,stop)),0,start//g);start=stop
 expected=np.concatenate(expected)
 dtype=np.dtype([(str(i),"<u4") for i in range(5)])
 aa=np.sort(actual.view(dtype).reshape(-1));ee=np.sort(expected.view(dtype).reshape(-1))
 match=len(aa)==len(ee) and np.array_equal(aa,ee)
 result=dict(delta_scale_multiset_match=bool(match),expected_records=len(ee),observed_records=len(aa),
  reference_method="exact int64 dyadic lattice with proven <2^53 conversion" if lattice else "Python arbitrary-precision integer subtotal then IEEE FP32 RNE",
  scope="All incoming rounded deltas, first descriptors and FP16-widened scales per output; observed order independently replayed by replay.cpp")
 c.save(folder/"partial_reference_check.json",result)
 if not match:
  idx=np.flatnonzero(aa!=ee)[:10] if len(aa)==len(ee) else []
  c.save(folder/"partial_reference_outliers.json",[dict(observed=tuple(int(v) for v in aa[i]),expected=tuple(int(v) for v in ee[i])) for i in idx])
 return result
def main():
 rows=[]
 for path in sorted((c.ROOT/"runs").glob("*/*/result.json")):
  item=json.loads(path.read_text())
  if item.get("result")!="COMPLETE":continue
  out=path.parent/"partial_reference_check.json"
  result=json.loads(out.read_text()) if out.exists() else verify(path.parent)
  rows.append(dict(suite=item["suite"],case=item["case"],B=item["B"],RF=item["RF"],YS=item["YS"],mode=item["mode"],precision=item["precision"],**result))
  print(path.parent.name,result["delta_scale_multiset_match"],flush=True)
 if rows:
  with (c.ROOT/"partial_checks.csv").open("w") as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=="__main__":main()
