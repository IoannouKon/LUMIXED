from pathlib import Path
import os,json,subprocess
import common as c
ROOT=c.ROOT;CY=c.CY;OLD=Path(os.environ['ACCURACY_ROOT'])
simdir=ROOT/'build/exact/sim';jar=ROOT/'cache/exact_generator/generator.jar';dram=OLD/'build/B8_RF4_YS4_unscaled/dramsim'
cmd=['make','-f',str(CY/'sims/verilator/Makefile'),'-j1',f'base_dir={CY}',f'sim_dir={simdir}','CONFIG=PublicationExact','CONFIG_PACKAGE=publicationcycles',f'GENERATOR_CLASSPATH={jar}',f'TAPEOUT_CLASSPATH={c.TAPEOUT}',f'dramsim_dir={dram}',f'dramsim_lib={dram}/libdramsim.a','SBT=/bin/false','CHIPYARD_SCALA_SOURCES=','CHIPYARD_VLOG_SOURCES=','TAPEOUT_SCALA_SOURCES=','TAPEOUT_VLOG_SOURCES=','SCALA_BUILDTOOL_DEPS=','SBT_SOURCES=','NUMACTL=0','-o',str(c.TAPEOUT),'default']
c.run(cmd,simdir,ROOT/'cache/exact_rocket_build.log')
sim=simdir/'simulator-chipyard.harness-PublicationExact'
source=OLD/'runs/main/B8_RF4_YS4_ID8_unscaled_W8_Q'
host=ROOT/'raw/rocket_control_inputs';host.mkdir(parents=True,exist_ok=True)
for name in ['harness.c','lumixed_api.h','lumixed_rocc.h','rocc.h','vectors.S']:(host/name).write_bytes((source/name).read_bytes())
ds=ROOT/'raw/control_inputs/W8_K64'
for name in ['input.bin','weights.bin','expected.bin']:(host/name).write_bytes((ds/name).read_bytes())
compile=json.loads((source/'compile.command.json').read_text())
compile=[('-DCIN_MAX=64' if x.startswith('-DCIN_MAX=') else '-DCOUT_MAX=8' if x.startswith('-DCOUT_MAX=') else x) for x in compile]
c.run(compile,host,host/'compile.log')
elf=host/'test.riscv';rows=[]
rounded=OLD/'build/B8_RF4_YS4_unscaled/sim/simulator-chipyard.harness-RoundedB8RF4YS4ID8Unscaled'
for mode,exe in [('exact',sim),('rounded',rounded)]:
 folder=ROOT/'raw/rocket_control'/mode;folder.mkdir(parents=True,exist_ok=True)
 env=c.environment();env['LUMIXED_TRACE_PATH']=str(folder/'retirement.bin')
 command=list(map(str,[exe,'+permissive','+max-cycles=1000000000',f'+loadmem={elf}','+permissive-off',elf]))
 c.run(command,folder,folder/'simulation.log') if mode=='exact' else None
 if mode=='rounded':
  with (folder/'simulation.log').open('wb') as o:subprocess.run(command,cwd=folder,env=env,stdout=o,stderr=subprocess.STDOUT,check=True)
 import re
 raw=(folder/'simulation.log').read_bytes();assert b'BENCH_GUARDS PASS' in raw
 marker=re.search(rb'BENCH_BINARY (\d+)\n',raw);payload=raw[marker.end():marker.end()+128]
 assert payload==(host/'expected.bin').read_bytes()
 row=dict(arithmetic=mode,elf_sha256=c.sha(elf),simulator_sha256=c.sha(exe),**{k.decode():int(v) for k,v in re.findall(rb'(\w+)=(\d+)',re.search(rb'BENCH_CYCLES ([^\n]+)',raw)[1])})
 rows.append(row);print('ROCKET CONTROL',row,flush=True)
c.save(ROOT/'rocket_exact_vs_rounded_control.json',rows)
