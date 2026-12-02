#!/usr/bin/env python3
"""Inspect source, memory runtime and structural arithmetic instances. No synthesis."""
from pathlib import Path
import os,json,re,shutil
import common as c
ROOT=c.ROOT;BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
def main():
 sources=json.loads((ROOT/'source_provenance.json').read_text())['production_source_hashes']
 assert all(c.sha(ROOT.parents[1]/'src/main/scala'/k)==v for k,v in sources.items())
 records=[]
 for lanes in [1,2,4]:
  if lanes==4:folder=OLD/'build/B8_RF4_YS4_scaled'
  else:folder=Path(json.loads((ROOT/f'manifests/GS{lanes}.json').read_text())['folder'])
  gen=next((folder/'sim/generated-src').glob('*/gen-collateral'))
  modules={}
  for f in list(gen.glob('*.sv'))+list(gen.glob('*.v')):
   for name in re.findall(r'(?m)^module\s+(\w+)',f.read_text()):modules[name]=f
  top=modules['LUMIXEDExample'].read_text()
  memory=re.search(r'(?m)^\s+(\w+)\s+outputMemory\s*\(',top)[1]
  engine=re.search(r'(?m)^\s+(\w+)\s+groupEngine\s*\(',top)[1]
  fmas=re.findall(r'(?m)^\s+(FP32AccumulatorFMA\w*)\s+\w+\s*\(',modules[memory].read_text())
  conversions=re.findall(r'(?m)^\s+(FixedToFP32\w*)\s+\w+\s*\(',modules[engine].read_text())
  assert len(fmas)==lanes,(lanes,fmas)
  pending=['LUMIXEDExample'];used=set()
  while pending:
   f=modules[pending.pop()]
   if f in used:continue
   used.add(f);pending+=list(set(re.findall(r'\b[A-Za-z_]\w*\b',f.read_text())).intersection(modules)-{n for n,p in modules.items() if p in used})
  out=ROOT/'raw/rtl'/f'GS{lanes}';out.mkdir(parents=True,exist_ok=True)
  for f in used:
   dest=out/f.name
   if not dest.exists() or c.sha(dest)!=c.sha(f):shutil.copy2(f,dest)
  record=dict(GROUP_SCALE_YS=lanes,FP32_FMA_instances=len(fmas),fixed_to_FP32_instances=len(conversions),output_rows=4,
   FMA_instance_reduction_percent=100*(4-len(fmas))/4,measured_resource_savings=False,
   RTL_files=[dict(path=str((out/f.name).relative_to(ROOT)),bytes=f.stat().st_size,sha256=c.sha(f)) for f in sorted(used)])
  records.append(record)
 # The C++ memory-manager sources and DRAM inputs must remain byte-identical.
 baseline=OLD/'build/B8_RF4_YS4_scaled'
 original=next((baseline/'sim/generated-src').glob('*/gen-collateral'))
 runtime=[]
 for lanes in [1,2]:
  variant=Path(json.loads((ROOT/f'manifests/GS{lanes}.json').read_text())['folder'])
  gen=next((variant/'sim/generated-src').glob('*/gen-collateral'))
  files=[]
  for name in ['mm.cc','mm.h','SimDRAM.cc','mm_dramsim2.cc']:
   assert c.sha(original/name)==c.sha(gen/name),name
   files.append(dict(name=name,sha256=c.sha(gen/name)))
  for f in (baseline/'dramsim').iterdir():
   if f.is_file() and (variant/'dramsim'/f.name).is_file():assert c.sha(f)==c.sha(variant/'dramsim'/f.name)
  runtime.append(dict(GROUP_SCALE_YS=lanes,memory_sources_identical=True,files=files))
 c.save(ROOT/'structural_RTL_comparison.json',records);c.save(ROOT/'memory_provenance.json',runtime)
 print('Structural RTL/source/memory inspection PASS',flush=True)
if __name__=='__main__':main()
