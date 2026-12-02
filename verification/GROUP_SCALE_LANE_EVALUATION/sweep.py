#!/usr/bin/env python3
"""Detached, locked, resumable sweep and automatic post-processing."""
from pathlib import Path
import os,sys,json,time,subprocess,fcntl,traceback,argparse
ROOT=Path(__file__).resolve().parent
def save(p,value):
 tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(value,indent=2)+'\n');tmp.replace(p)
def run():
 cache=ROOT/'cache';cache.mkdir(exist_ok=True)
 lock=(cache/'sweep.lock').open('a')
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:return 0
 complete=cache/'completion.json'
 if complete.exists():complete.rename(cache/f'completion_previous_{time.time_ns()}.json')
 save(cache/'status.json',dict(state='RUNNING',pid=os.getpid(),start_time=time.time()))
 stage='prepare'
 try:
  with (cache/'prepare.log').open('ab') as out:subprocess.run([sys.executable,str(ROOT/'prepare_configuration.py')],stdout=out,stderr=subprocess.STDOUT,check=True)
  stage='simulations';workers=[]
  for lanes in [1,2]:
   f=(cache/f'worker_GS{lanes}.log').open('ab')
   workers.append(subprocess.Popen([sys.executable,'-u',str(ROOT/'run_variant.py'),'--lanes',str(lanes)],stdout=f,stderr=subprocess.STDOUT,env=os.environ.copy()));f.close()
  codes=[p.wait() for p in workers];save(cache/'worker_exit_codes.json',dict(GS1=codes[0],GS2=codes[1]))
  if any(codes):raise RuntimeError('A simulation worker failed; successful cases remain cached')
  archive=Path(os.environ.get('LANE_RAW_ARCHIVE',str(ROOT.parents[2]/'LUMIXED-publication-artifacts/group-scale-lane-raw-evidence.tar.gz')))
  for script,args in [('inspect_rtl.py',[]),('compare_retirements.py',[]),('finalize.py',['--archive',str(archive)]),('review.py',['--archive',str(archive)])]:
   stage=script
   with (cache/f'{script}.log').open('ab') as out:subprocess.run([sys.executable,str(ROOT/script),*args],stdout=out,stderr=subprocess.STDOUT,check=True)
  save(complete,dict(state='READY',exit_code=0,completed_time=time.time(),archive=str(archive)));return 0
 except Exception as e:
  traceback.print_exc()
  save(complete,dict(state='FAILED',exit_code=1,stage=stage,error=str(e),completed_time=time.time()));return 1
def main():
 p=argparse.ArgumentParser();p.add_argument('--detach',action='store_true');args=p.parse_args()
 cache=ROOT/'cache';cache.mkdir(exist_ok=True)
 if args.detach:
  pidfile=cache/'runner_pid.json'
  if pidfile.exists():
   pid=json.loads(pidfile.read_text())['pid']
   try:
    command=Path(f'/proc/{pid}/cmdline').read_bytes()
    if str(ROOT/'sweep.py').encode() in command:print('Already running:',pid);return 0
   except OSError:pass
  env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
  with (cache/'sweep.log').open('ab') as out:
   child=subprocess.Popen([sys.executable,'-u',str(ROOT/'sweep.py')],stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True,env=env)
  save(pidfile,dict(pid=child.pid,started=time.time()));print('Detached sweep started:',child.pid);return 0
 return run()
if __name__=='__main__':raise SystemExit(main())
