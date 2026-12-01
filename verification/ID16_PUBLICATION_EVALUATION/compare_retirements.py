#!/usr/bin/env python3
"""Compare ID16 and original ID8 Rocket retirement operands without simulation."""
from pathlib import Path
import os,json,gzip,sys
import common as c
ROOT=c.ROOT;BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
sys.path.append(str(OLD));from metrics import np
def main():
 results=[]
 for f in sorted((ROOT/'raw').glob('B*/result.json')):
  row=json.loads(f.read_text())
  if row['output_matches_id8']:continue
  current=f.parent/'retirement.bin.gz'
  previous=BASE/'raw/rocket'/row['baseline_case']/'retirement.bin.gz'
  if not previous.exists():previous=OLD/'runs/soc_crosscheck'/row['baseline_case']/'retirement.bin.gz'
  assert previous.exists()
  def load(path):return np.frombuffer(gzip.decompress(path.read_bytes()),dtype='<u4').reshape(-1,7)
  a=load(previous);b=load(current);assert a.shape==b.shape
  def normalize_and_order(x):
   y=x[:,:5].copy();ignore=(y[:,2]!=0)&(y[:,3]==0)
   assert np.all(np.isfinite(y[ignore,4].copy().view('<f4')))
   y[ignore,4]=0 # only a finite scale on first zero-delta initialization
   ids=y[:,0].astype('u8')*row['N']+y[:,1]
   order=np.argsort(ids,kind='stable');y=y[order];ids=ids[order]
   starts=np.r_[True,ids[1:]!=ids[:-1]]
   assert int(starts.sum())==row['R']*row['N']
   assert np.all(y[starts,2]==1) and np.all(y[~starts,2]==0),'Repeated/missing initialization'
   return y
  oa=normalize_and_order(a);ob=normalize_and_order(b)
  def canonical(x):
   products=x[:,[0,1,3,4]]
   return products[np.lexsort(tuple(products[:,i] for i in [3,2,1,0]))]
  equal=np.array_equal(canonical(oa),canonical(ob))
  differing=np.any(oa!=ob,axis=1);idx=np.flatnonzero(differing);example=None
  if len(idx):
   pos=int(idx[0]);r,col=map(int,oa[pos,:2])
   ia=np.flatnonzero((oa[:,0]==r)&(oa[:,1]==col));ib=np.flatnonzero((ob[:,0]==r)&(ob[:,1]==col))
   example=dict(row=r,column=col,first_difference_index=pos-int(ia[0]),
    id8=[dict(first=int(v[2]),delta=f'{int(v[3]):08x}',scale=f'{int(v[4]):08x}') for v in oa[ia][:16]],
    id16=[dict(first=int(v[2]),delta=f'{int(v[3]):08x}',scale=f'{int(v[4]):08x}') for v in ob[ib][:16]])
  result=dict(case=row['case'],id8_retirement_sha256=c.sha(previous),id16_retirement_sha256=c.sha(current),
   retirement_records=int(len(a)),same_per_output_operand_multiset=bool(equal),ordered_operand_mismatches=int(differing.sum()),
   exactly_one_initialization_per_output=True,zero_delta_initializer_scale_finite_verified=True,representative_trace=example,
   numerical=json.loads((f.parent/'numerical.json').read_text()))
  results.append(result);c.save(ROOT/'retirement_order_comparison.json',results)
  print('RETIREMENT COMPARISON',row['case'],'same multiset',equal,'ordered differences',len(idx),flush=True)
 if not results:c.save(ROOT/'retirement_order_comparison.json',[])
 print('Retirement comparisons complete:',len(results),flush=True)
if __name__=='__main__':main()
