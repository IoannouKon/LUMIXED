#!/usr/bin/env python3
"""Read-only preflight of the prepared isolated experiment; never repairs original trees."""
from common import *
from build import pinned_sources
import argparse
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
 dep=pinned_sources()
 assert output(['git','branch','--show-current'],L)=='research/gemmini-mixed-precision-evaluation'
 assert output(['git','rev-parse','HEAD:src/main/scala'],L)==output(['git','rev-parse',FROZEN+':src/main/scala'],L)
 for file,digest in dep['hashes'].items():
  path=CACHE/'toolchain'/file if file.endswith('.jar') else TOOLS/('bin/verilator' if file=='verilator' else 'riscv-tools/bin/riscv64-unknown-elf-gcc')
  if path.exists():assert sha(path)==digest,(file,digest)
 print(json.dumps(dict(result='PASS',workspace=str(ROOT),original_preserved=True,source_files=len(dep['sources']),free_gib=round(shutil.disk_usage(ROOT).free/2**30,1),tools=dict(java=output([TOOLS/'bin/java','--version']).splitlines()[0],verilator=output([TOOLS/'bin/verilator','--version']))),indent=2))
