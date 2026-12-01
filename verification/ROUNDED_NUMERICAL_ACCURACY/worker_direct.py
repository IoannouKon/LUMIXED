#!/usr/bin/env python3
import argparse,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('worker',choices=['A','B']);a=p.parse_args()
configs={'A':[(8,4,4,8),(4,4,4,8)],'B':[(8,8,2,8),(16,4,2,8)]}
for config in configs[a.worker]:
 subprocess.run([sys.executable,root/'direct_run.py','--config',*map(str,config)],cwd=root,check=True)
print('DIRECT WORKER',a.worker,'FINISHED',flush=True)
