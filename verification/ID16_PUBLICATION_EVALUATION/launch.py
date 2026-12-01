#!/usr/bin/env python3
"""Run the two disjoint ID16 geometry workers; preserve every log/status."""
from pathlib import Path
import subprocess,os,sys,time,json
root=Path(__file__).resolve().parent
(root/'cache').mkdir(exist_ok=True)
procs={};positions={}
for name in ['A','B']:
 log=root/f'cache/worker_{name}.log'
 f=log.open('ab');start_position=log.stat().st_size
 procs[name]=subprocess.Popen([sys.executable,str(root/'run_id16.py'),'--worker',name],env=os.environ.copy(),stdout=f,stderr=subprocess.STDOUT)
 f.close();positions[name]=start_position
(root/'cache/worker_pids.json').write_text(json.dumps({k:p.pid for k,p in procs.items()}))
reported=set()
while True:
 for name,p in procs.items():
  path=root/f'cache/worker_{name}.log'
  with path.open('r') as f:f.seek(positions[name]);value=f.read();positions[name]=f.tell()
  if value:print(value,end='',flush=True)
  code=p.poll()
  if code is not None and name not in reported:
   print('WORKER EXIT',name,code,flush=True);reported.add(name)
 if len(reported)==2:break
 time.sleep(20)
codes={k:p.returncode for k,p in procs.items()}
(root/'cache/worker_exit_codes.json').write_text(json.dumps(codes))
raise SystemExit(0 if all(v==0 for v in codes.values()) else 1)
