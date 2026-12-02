#!/usr/bin/env python3
"""All 30 variants: exact operand-multiset and ordered-arithmetic evidence."""
from pathlib import Path
import os,json,gzip,sys
import common as c
ROOT=c.ROOT;BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
sys.path.append(str(OLD));from metrics import np
def main():
 results=[]
 for f in sorted((ROOT/'raw').glob('GS*/result.json')):
  row=json.loads(f.read_text());new=f.parent/'retirement.bin.gz';old=BASE/'raw/rocket'/row['baseline_case']/'retirement.bin.gz'
  def load(p):return np.frombuffer(gzip.decompress(p.read_bytes()),dtype='<u4').reshape(-1,7)
  a=load(old);b=load(new);assert a.shape==b.shape
  def ordered(x):
   y=x[:,:5].copy();ignore=(y[:,2]!=0)&(y[:,3]==0)
   assert np.all(y[y[:,2]!=0,3]==0) # hardware initialization bypasses FMA completely
   y[ignore,4]=0
   ids=y[:,0].astype('u8')*row['N']+y[:,1];order=np.argsort(ids,kind='stable');y=y[order];ids=ids[order]
   first=np.r_[True,ids[1:]!=ids[:-1]];assert first.sum()==row['R']*row['N']
   assert np.all(y[first,2]==1) and np.all(y[~first,2]==0)
   return y
  x=ordered(a);y=ordered(b)
  def canonical(v):
   p=v[:,[0,1,3,4]];return p[np.lexsort(tuple(p[:,i] for i in [3,2,1,0]))]
  same=np.array_equal(canonical(x),canonical(y));different=int(np.count_nonzero(np.any(x!=y,axis=1)))
  assert same,(row['case'],'Fragment operands differ')
  def retirement_profile(v):
   active=v[v[:,2]==0,6];cycles,counts=np.unique(active,return_counts=True)
   return dict(contribution_rows=int(len(active)),active_cycles=int(len(cycles)),max_committed_rows_per_cycle=int(counts.max()),span_cycles=int(cycles[-1])-int(cycles[0])+1)
  profiles=dict(baseline=retirement_profile(a),variant=retirement_profile(b))
  assert profiles['variant']['max_committed_rows_per_cycle']==row['GROUP_SCALE_YS'] and profiles['baseline']['max_committed_rows_per_cycle']==4
  result=dict(retirement_profiles=profiles,case=row['case'],same_per_output_operand_multiset=bool(same),retirement_records=int(len(a)),ordered_operand_mismatches=different,
   exactly_one_initialization_per_output=True,zero_delta_initialization_bypasses_FMA=True,
   baseline_trace_sha256=c.sha(old),variant_trace_sha256=c.sha(new),outputs_identical=row['output_matches_baseline'])
  results.append(result);c.save(ROOT/'retirement_comparison.json',results)
 assert len(results)==30
 print('All 30 operand multisets verified',flush=True)
if __name__=='__main__':main()
