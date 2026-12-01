#!/usr/bin/env python3
"""Compare archived direct-TL and new Rocket retirement operands without simulation."""
import os,gzip,json,csv,sys
from pathlib import Path
import common as c
OLD=Path(os.environ['ACCURACY_ROOT']);sys.path.insert(0,str(OLD))
from metrics import np,metrics
ROOT=c.ROOT
from rocket_sweep import allrows
rows=[]
for z in allrows():
 mode='scaled' if z['scaling']=='ON' else 'unscaled'
 case=f"B{z['B']}_RF{z['RF']}_YS{z['YS']}_ID8_{mode}_W{z['W']}_{z['projection']}"
 rows.append(dict(case=case,identical='True' if z['output_sha256']==c.sha(OLD/'runs/main'/case/'output.bin') else 'False'))
results=[]
for row in rows:
 if row['identical']=='True':continue
 case=row['case']; old=OLD/'runs/main'/case; new=ROOT/'raw/rocket'/case
 def load(path):return np.frombuffer(gzip.decompress(path.read_bytes()),dtype='<u4').reshape(-1,7)
 a=load(old/'retirement.bin.gz');b=load(new/'retirement.bin.gz')
 assert a.shape==b.shape
 def normalized(x):
  y=x[:,:5].copy();init=y[:,2]!=0
  assert np.all(y[init,3]==0) and np.all(np.isfinite(y[init,4].copy().view('<f4')))
  y[init,4]=0 # finite scale is immaterial for the first zero-delta clear
  return y
 a_original=a;b_original=b;a=normalized(a);b=normalized(b)
 def canonical(x):return x[np.lexsort(tuple(x[:,i] for i in [4,3,2,1,0])),:5]
 ca=canonical(a);cb=canonical(b)
 equal=np.array_equal(ca,cb)
 n=int(json.loads((old/'result.json').read_text())['metadata']['N'])
 def ordered(x):return x[np.argsort(x[:,0].astype('u8')*n+x[:,1],kind='stable'),:5]
 oa=ordered(a);ob=ordered(b)
 differs=np.any(oa!=ob,axis=1);idx=np.flatnonzero(differs)
 first=[]
 if len(idx):
  pos=int(idx[0]);r,col=map(int,oa[pos,:2])
  ia=np.flatnonzero((oa[:,0]==r)&(oa[:,1]==col));ib=np.flatnonzero((ob[:,0]==r)&(ob[:,1]==col))
  first=dict(row=r,column=col,first_ordered_mismatch=pos-int(ia[0]),archived=[dict(first=int(v[2]),delta=f'{int(v[3]):08x}',scale=f'{int(v[4]):08x}') for v in oa[ia][:16]],rocket=[dict(first=int(v[2]),delta=f'{int(v[3]):08x}',scale=f'{int(v[4]):08x}') for v in ob[ib][:16]])
 numeric,_=metrics(new/'output.bin',old/'output.bin')
 result=dict(case=case,retirement_records=int(len(a)),zero_delta_initialization_scale_normalized=True,initialization_delta_zero_and_scales_finite_verified=True,same_per_output_operand_multiset=bool(equal),ordered_operand_mismatches=int(np.sum(differs)),outputs_differing=int(numeric['elements']-numeric['bit_exact_matches']),cross_boundary_metrics=numeric,first_order_example=first,rocket_arithmetic=json.loads((new/'numerical.json').read_text())['arithmetic'])
 results.append(result)
 c.save(ROOT/'cross_boundary_retirement_comparison.json',results)
 print(case,'same_multiset',equal,'ordered_differences',int(np.sum(differs)),'output_differences',result['outputs_differing'],flush=True)
