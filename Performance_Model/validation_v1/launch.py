#!/usr/bin/env python3
import fcntl,json,os,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
out=Path('/home/kioannou/lumixed-model-v1-build');out.mkdir(parents=True,exist_ok=True)
with (out/'workflow.lock').open('a') as f:
 try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:raise SystemExit('Workflow active; duplicate launch rejected')
 fcntl.flock(f,fcntl.LOCK_UN)
with (out/'workflow.log').open('ab',buffering=0) as log:
 p=subprocess.Popen(['nohup','bash',str(root/'resume.sh')],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True,cwd=out)
os.kill(p.pid,0);(out/'pid').write_text(str(p.pid)+'\n')
print(json.dumps({'pid':p.pid,'log':str(out/'workflow.log'),'detached':True}))
