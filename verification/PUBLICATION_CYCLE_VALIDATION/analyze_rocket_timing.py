#!/usr/bin/env python3
"""Stream read-only Rocket controller traces; no RTL changes or simulations."""
from pathlib import Path
import csv,json,collections,argparse
ROOT=Path(__file__).resolve().parent
def analyze(mode):
 p=ROOT/'raw/rocket_timing_trace'/mode/'controller.csv'
 buckets=collections.defaultdict(collections.Counter)
 previous_even=None; first=None; last=None; valid=0; odd_pairs=0; odd_pair_differences=0
 with p.open() as f:
  for raw in csv.DictReader(f):
   # TestDriver is 2x the accelerator clock: every even sample and its
   # following odd sample must be identical apart from trace tick.
   if int(raw['cycle'])%2:
    if previous_even is not None:
     odd_pairs+=1
     odd_pair_differences+=any(raw[k]!=previous_even[k] for k in raw if k!='cycle')
    continue
   previous_even=raw
   r={k:int(v) for k,v in raw.items()}
   # Ignore randomized pre-reset state. Real workload begins at cleared counters.
   if any(r[k]>1000000000 for k in r if k.startswith('PC_')):continue
   if first is None:first=r
   last=r;valid+=1
   b=buckets[(r['state'],r['k'])]
   b['samples']+=1
   b['issue']+=r['issue'];b['live']+=bool(r['live']);b['pending']+=bool(r['pending'])
   b['serial_tl_valid']+=bool(r['serial_tl_valid']);b['d_valid']+=bool(r['d_valid'])
   if r['state']==4:
    category='issue' if r['issue'] else 'tail_column_done' if r['column']>=2048 else 'wait_buffer' if not r['buffer_ready'] else 'other_no_issue'
    b['category_'+category]+=1
    if category=='wait_buffer':
     b['wait_outstanding']+=bool(r['outstanding'])
     b['wait_response_ready']+=bool(r['response_ready'])
     b['wait_serial_tl_valid']+=bool(r['serial_tl_valid'])
   if 'first_testdriver_tick' not in b:b['first_testdriver_tick']=r['cycle']
   b['last_testdriver_tick']=r['cycle']
 result=[dict(arithmetic=mode,state=state,k=k,**dict(vals)) for (state,k),vals in sorted(buckets.items())]
 assert odd_pair_differences==0,odd_pair_differences
 return result,dict(valid_accelerator_cycles=valid,testdriver_ticks_per_accelerator_cycle=2,identical_even_odd_pairs=odd_pairs,odd_pair_differences=odd_pair_differences,first=first,last=last)
def main():
 allrows=[];meta={}
 for mode in ['exact','rounded']:
  rows,meta[mode]=analyze(mode);allrows.extend(rows)
 keys=list(dict.fromkeys(k for r in allrows for k in r))
 with (ROOT/'rocket_timing_trace_by_window.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys,lineterminator='\n');w.writeheader();w.writerows(allrows)
 sums={}
 for mode in ['exact','rounded']:
  sums[mode]={}
  for state in sorted({r['state'] for r in allrows}):
   subset=[r for r in allrows if r['arithmetic']==mode and r['state']==state]
   sums[mode][state]={k:sum(r.get(k,0) for r in subset) for k in keys if k not in ['arithmetic','state','k','first_testdriver_tick','last_testdriver_tick']}
 delta={s:{k:sums['rounded'].get(s,{}).get(k,0)-sums['exact'].get(s,{}).get(k,0) for k in sums['exact'].get(s,{})} for s in sums['exact']}
 result=dict(summary=sums,delta=delta,trace_metadata=meta)
 (ROOT/'rocket_timing_trace_analysis.json').write_bytes((json.dumps(result,indent=2)+'\n').encode('utf-8'))
 print(json.dumps(dict(summary=sums,delta=delta),indent=2))
if __name__=='__main__':main()
