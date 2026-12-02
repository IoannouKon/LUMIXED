#!/usr/bin/env python3
"""Launch fully detached; no polling or waiting for the experiment."""
import fcntl,json,os,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
out=Path('/home/kioannou/ku-configuration-sweep-build');out.mkdir(parents=True,exist_ok=True)
with (out/'sweep.lock').open('a') as lock:
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:raise SystemExit('Sweep active; duplicate launch rejected')
 fcntl.flock(lock,fcntl.LOCK_UN)
with (out/'sweep.log').open('ab',buffering=0) as log:
 p=subprocess.Popen(['nohup','bash',str(root/'resume.sh')],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True,cwd=out)
os.kill(p.pid,0)
(out/'pid').write_text(str(p.pid)+'\n')
print(json.dumps({'pid':p.pid,'log':str(out/'sweep.log'),'detached':True,'supported_configurations':5,'projection_cases':50}))
