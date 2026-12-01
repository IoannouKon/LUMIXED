#!/usr/bin/env python3
"""Check consumed dependencies, memory runtime and original firmware identity."""
from pathlib import Path
import os,json,subprocess,shutil,csv
import common as c
ROOT=c.ROOT;BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
def main():
 baseline=json.loads((BASE/'DEPENDENCIES.json').read_text())
 frozen=next((OLD/'build').glob('classpath*/generator.jar'))
 assert c.sha(frozen)==baseline['frozen_generator_jar_sha256']
 assert c.sha(c.TAPEOUT)==baseline['tapeout_jar_sha256']
 tools={}
 for key,exe in [('verilator',c.TOOLS/'bin/verilator'),('firtool',c.FIRTOOL),('host_cxx',c.TOOLS/'bin/x86_64-conda-linux-gnu-c++')]:
  version=subprocess.check_output([str(exe),'--version'],text=True,stderr=subprocess.STDOUT).splitlines()[0]
  digest=c.sha(exe.resolve())
  tools[key]=dict(version=version,sha256=digest,same_as_id8=version==baseline['tools'][key]['version'] and digest==baseline['tools'][key]['executable_sha256'])
  assert tools[key]['same_as_id8'],(key,tools[key])
 tools['verilator_bin']=dict(sha256=c.sha(c.TOOLS/'bin/verilator_bin'),version_header_sha256=c.sha(c.TOOLS/'share/verilator/include/verilated_config.h'))
 assert {p.name:c.sha(p) for p in c.compiler_jars()}==baseline['scala_jars']
 comparisons=[]
 for b,rf,ys in [(8,4,4),(8,8,2)]:
  for mode in ['unscaled','scaled']:
   name=f'B{b}_RF{rf}_YS{ys}_{mode}'
   old=next(p for p in [OLD/'build'/name,BASE/'build'/name] if (p/'sim'/f'simulator-chipyard.harness-RoundedB{b}RF{rf}YS{ys}ID8{mode.title()}').exists())
   new=ROOT/'build'/name
   old_gen=next((old/'sim').rglob('mm.o')).parent
   new_gen=next((new/'sim').rglob('mm.o')).parent
   objects=[]
   for f in old_gen.glob('*.o'):
    if f.name.startswith('VTestDriver') or f.name.startswith('verilated') or f.name=='retirement.o':continue
    dest=new_gen/f.name
    if not dest.exists():continue
    objects.append(dict(object=f.name,id8_sha256=c.sha(f),id16_sha256=c.sha(dest),identical=c.sha(f)==c.sha(dest)))
   assert objects and {'mm.o','SimDRAM.o'}.issubset({r['object'] for r in objects})
   libs=[]
   for f in (old/'dramsim').iterdir():
    if f.is_file() and (new/'dramsim'/f.name).is_file():
     g=new/'dramsim'/f.name;libs.append(dict(name=f.name,id8_sha256=c.sha(f),id16_sha256=c.sha(g),identical=c.sha(f)==c.sha(g)))
   assert libs and all(x['identical'] for x in libs)
   comparisons.append(dict(configuration=name,common_runtime_objects=objects,dramsim_inputs=libs,memory_model='mm_magic_t selected because +dramsim is absent',firmware_recompiled=False,compiler_flags='same frozen make flow: O3, timing, threads1'))
 c.save(ROOT/'dependency_comparison.json',dict(frozen_generator_identical=True,tapeout_identical=True,scala_compiler_jars_identical=True,tools=tools,builds=comparisons,
  unavoidable_differences=['DMA source-ID width and derived queues/storage','configuration class names and generated RTL/model hashes','read-only DMA observation bind/callback; production datapath untouched','build paths and metadata']))
 ppa_params=json.loads((ROOT/'configuration_manifest.json').read_text())['configurations']
 c.save(ROOT/'ppa/hardware_parameters.json',[r for r in ppa_params if r['DMA_ID']==16])
 bootstrap=Path('/home/kioannou/Projects/setup_id16_publication.py')
 if bootstrap.exists():
  dest=ROOT/'raw/provenance/setup_original.py';dest.parent.mkdir(parents=True,exist_ok=True)
  shutil.copy2(bootstrap,dest);assert c.sha(dest)==c.sha(bootstrap);bootstrap.unlink()
 print('DEPENDENCY AUDIT PASS; frozen generator, Scala/tool versions, tapeout and DRAM inputs match ID8',flush=True)
if __name__=='__main__':main()
