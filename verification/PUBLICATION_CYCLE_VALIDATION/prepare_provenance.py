from pathlib import Path
import os,json,subprocess,re,shutil
import common as c
ROOT=c.ROOT;OLD=Path(os.environ['ACCURACY_ROOT']);LMX=ROOT.parents[1]
tools={}
for key,exe in [('verilator',c.TOOLS/'bin/verilator'),('firtool',c.FIRTOOL),('host_cxx',c.TOOLS/'bin/x86_64-conda-linux-gnu-c++'),('riscv_gcc',OLD.parent/'MIXED_WIDTH_V1/cache/gcc13/riscv-tools/bin/riscv64-unknown-elf-gcc')]:
 tools[key]=dict(version=subprocess.check_output([str(exe),'--version'],text=True,stderr=subprocess.STDOUT).splitlines()[0],executable_sha256=c.sha(exe.resolve()))
deps=dict(base_chipyard_jar_sha256=c.sha(c.BASE_JAR),tapeout_jar_sha256=c.sha(c.TAPEOUT),frozen_generator_jar_sha256=c.sha(next((OLD/'build').glob('classpath*/generator.jar'))),scala_jars={p.name:c.sha(p) for p in c.compiler_jars()},tools=tools)
deps['chipyard_checkout_gitlinks']=subprocess.check_output(['git','ls-tree','HEAD','--','generators/rocket-chip','generators/hardfloat','generators/testchipip','generators/diplomacy','tools/DRAMSim2'],cwd=c.CY,text=True).splitlines()
deps['qualification']='Recorded checkout gitlinks are informational; binary identity for controlled pairs is established by consumed generator/dependency hashes. Historical exact dependency class/source mapping is not established.'
c.save(ROOT/'DEPENDENCIES.json',deps)
h=json.loads((ROOT/'historical_build_comparison.json').read_text())
h['old_exact_build_pipeline']='Archived run_benchmark.py compiles only the configuration Scala file and copies the prebuilt chipyard.jar. It does not rebuild or validate production LUMIXED classes against the recorded source hashes.'
h['source_to_binary_risk']='Stale production classes cannot be ruled out for the historical exact JAR; no stale-class conclusion is asserted without that original JAR/class inventory.'
c.save(ROOT/'historical_build_comparison.json',h)
# Actual source constructor overrides and reusable C fixtures.
cfg=ROOT/'configurations';cfg.mkdir(exist_ok=True)
for path in list((OLD/'build').glob('classpath*/RoundedConfigs.scala'))+list((ROOT/'cache').rglob('PublicationExact*.scala')):
 shutil.copy2(path,cfg/path.name)
fixtures=ROOT/'fixtures';fixtures.mkdir(exist_ok=True)
for f in (OLD/'reference_sources/harness').glob('*'):
 if f.is_file():shutil.copy2(f,fixtures/f.name)
# The outer bootstrap is ours; its exact executed copy is already preserved locally.
outer=LMX/'bootstrap_cycle.py'
if outer.exists():
 assert (ROOT/'raw/provenance/bootstrap_original.py').read_bytes()==outer.read_bytes()
 outer.unlink()
for f in ROOT.glob('*.py'):compile(f.read_text(),str(f),'exec')
print('Dependency fingerprints, source-mapping qualification and fixtures saved; Python syntax valid',flush=True)
