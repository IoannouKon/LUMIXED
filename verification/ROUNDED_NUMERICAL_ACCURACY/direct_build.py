#!/usr/bin/env python3
import argparse,json,shutil,re
from pathlib import Path
import common as c
import build
def build_direct(config,mode):
 cls=build.name(config,mode);generator=build.jar()
 base=c.ROOT/"build"/f"B{config[0]}_RF{config[1]}_YS{config[2]}_{mode}";base.mkdir(parents=True,exist_ok=True)
 simdir=base/"sim";simdir.mkdir(exist_ok=True)
 dram=base/"dramsim";dram.mkdir(exist_ok=True)
 for p in (c.CY/"tools/DRAMSim2").iterdir():
  if p.is_file() and (p.suffix in (".h",".a",".so") or ".so." in p.name):shutil.copy2(p,dram/p.name)
 work=base/"direct";work.mkdir(exist_ok=True);exe=work/"obj/VAccuracy"
 key=dict(generator=c.sha(generator),driver=c.sha(c.ROOT/"accelerator_driver.cpp"),retire=c.sha(c.ROOT/"retirement.cpp"),config=config,mode=mode)
 complete=work/"complete.json"
 if complete.exists() and exe.exists() and json.loads(complete.read_text())["key"]==json.loads(json.dumps(key)):return exe,work
 cmd=["make","-f",c.CY/"sims/verilator/Makefile","-j1",f"base_dir={c.CY}",f"sim_dir={simdir}",
 f"CONFIG={cls}","CONFIG_PACKAGE=roundedaccuracy",f"GENERATOR_CLASSPATH={generator}",f"TAPEOUT_CLASSPATH={c.TAPEOUT}",
 f"dramsim_dir={dram}",f"dramsim_lib={dram}/libdramsim.a","SBT=/bin/false","CHIPYARD_SCALA_SOURCES=","CHIPYARD_VLOG_SOURCES=",
 "TAPEOUT_SCALA_SOURCES=","TAPEOUT_VLOG_SOURCES=","SCALA_BUILDTOOL_DEPS=","SBT_SOURCES=","NUMACTL=0","-o",c.TAPEOUT,"verilog"]
 c.run(cmd,simdir,work/"generate.log")
 generated=next((simdir/"generated-src").glob("*/gen-collateral"))
 observer=build.monitor(config,work,mode)
 candidates=sorted(generated.glob("*.sv"))+sorted(generated.glob("*.v"))
 modules={}
 for p in candidates:
  for module in re.findall(r"(?m)^module\s+(\w+)",p.read_text(errors="replace")):modules[module]=p
 pending=["LUMIXEDExample"];used=set()
 while pending:
  module=pending.pop();p=modules[module]
  if p in used:continue
  used.add(p)
  tokens=set(re.findall(r"\b[A-Za-z_]\w*\b",p.read_text(errors="replace")))
  pending.extend(name for name in tokens.intersection(modules) if modules[name] not in used)
 sources=sorted(used)
 cmd=["verilator","--cc","--exe","--build","--timing","--assert","-Wno-fatal","--top-module","LUMIXEDExample","--prefix","VAccuracy",
 "--Mdir",work/"obj","-j","1","-CFLAGS","-O3 -std=c++17",*sources,observer,c.ROOT/"accelerator_driver.cpp",c.ROOT/"retirement.cpp"]
 print("DIRECT BUILD",config,mode,flush=True);c.run(cmd,work,work/"build.log")
 c.save(complete,dict(key=key,simulator_sha256=c.sha(exe),scope="Unmodified accelerator RTL incl DMA; deterministic ordered TileLink responder, latency 6"))
 return exe,work
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--config",nargs=4,type=int,default=[8,4,4,8]);p.add_argument("--mode",default="unscaled",choices=["scaled","unscaled"])
 a=p.parse_args();print(build_direct(tuple(a.config),a.mode),flush=True)
