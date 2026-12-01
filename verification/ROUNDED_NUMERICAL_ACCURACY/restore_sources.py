#!/usr/bin/env python3
from pathlib import Path
import shutil
root=Path(__file__).resolve().parent
for src,dst in [(root/'source_snapshot/rtl',root/'cache/sources'),(root/'reference_sources/harness',root/'cache/harness')]:
 dst.mkdir(parents=True,exist_ok=True)
 for p in src.iterdir():
  if p.is_file() and not (dst/p.name).exists():shutil.copy2(p,dst/p.name)
print('Frozen source caches available')
