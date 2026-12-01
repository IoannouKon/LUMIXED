#!/usr/bin/env python3
import argparse,json,shutil,hashlib,re
from pathlib import Path
import common as c
CONFIGS=[(8,4,4,8),(8,8,2,8),(4,4,4,8),(16,4,2,8)]
def name(config,mode):
 b,rf,ys,ids=config
 return f"RoundedB{b}RF{rf}YS{ys}ID{ids}{mode.title()}"
def jar():
 source=sorted((c.ROOT/"cache/sources").glob("*.scala"))
 text="package roundedaccuracy\nimport org.chipsalliance.cde.config.Config\n"
 for config in CONFIGS:
  b,rf,ys,ids=config
  for mode in ("scaled","unscaled"):
   text+=f'''class {name(config,mode)} extends Config(
 new Config((site,here,up) => {{
  case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
   Rin=4,Cin=3072,Cout=3072,banks_per_row={b},table_capacity_factor={rf},parallel_rows={ys},GROUP_SCALE_YS={ys},
   FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
   DMA_Bytes=8,Dma_Ids={ids},W_BUFFS=2,ROUNDED_ACCUMULATION=true,
   GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED={str(mode=="scaled").lower()},DEBUG=true,
   SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 }}) ++ new chipyard.LUMIXEDRocketConfig)
'''
 key=hashlib.sha256((text+str([(p.name,c.sha(p)) for p in source])+c.sha(c.BASE_JAR)).encode()).hexdigest()[:12]
 work=c.ROOT/"build"/f"classpath_{key}";work.mkdir(parents=True,exist_ok=True)
 target=work/"generator.jar"
 if target.exists():return target
 cfg=work/"RoundedConfigs.scala";cfg.write_text(text)
 c.compile_scala(source+[cfg,c.CY/"generators/chipyard/src/main/scala/config/LUMIXEDConfigs.scala"],work/"classes")
 c.overlay_jar(work/"classes",target)
 return target
def monitor(config,folder,mode):
 ys=config[2];lines=['module RoundedAccuracyObserver(input clock, input reset, input [31:0] rowGroup, input [31:0] column, input first, input [31:0] scale']
 for y in range(ys):lines.append(f', input valid{y}, input [31:0] delta{y}, input [31:0] actual{y}')
 lines+=[');','import "DPI-C" function void rounded_accuracy_retire(input int unsigned row, column, first, delta, scale, actual, cycle);',
 'int unsigned cycle=0, col, base; bit init; logic [31:0] sc;']
 for y in range(ys):lines.append(f'bit v{y}; logic [31:0] d{y};')
 lines+=['always @(posedge clock) begin', 'cycle <= cycle+1; col <= column; base <= rowGroup*'+str(ys)+'; init <= first; sc <= scale;']
 for y in range(ys):lines.append(f'v{y} <= !reset && valid{y}; d{y} <= delta{y};')
 lines+=['end','always @(negedge clock) begin']
 for y in range(ys):lines.append(f'if(v{y}) rounded_accuracy_retire(base+{y},col,init,d{y},sc,actual{y},cycle);')
 lines+=['end','endmodule']
 ports=['.clock(clock)','.reset(reset)','.rowGroup(loops_cnt[31:0])','.column(32\'(outputMemory.io_updateColumn))',
        '.first(outputMemory.io_first)',('.scale(outputMemory.io_scale)' if mode=='scaled' else ".scale(32'h3f800000)")]
 for y in range(ys):
  ports += [f'.valid{y}(outputMemory.io_updateValid_{y})',f'.delta{y}(outputMemory.io_delta_{y})',
            f'.actual{y}(outputMemory.previousWords_{y}[31:0])']
 lines+=['bind LUMIXEDExample RoundedAccuracyObserver accuracy_observer('+','.join(ports)+');']
 path=folder/"observer.sv";path.write_text("\n".join(lines)+"\n");return path
def build(config,mode):
 folder=c.ROOT/"build"/f"B{config[0]}_RF{config[1]}_YS{config[2]}_{mode}";folder.mkdir(parents=True,exist_ok=True)
 cls=name(config,mode);generator=jar()
 sim=folder/"sim"/f"simulator-chipyard.harness-{cls}"
 key=dict(config=config,mode=mode,generator=c.sha(generator),monitor=c.sha(c.ROOT/"retirement.cpp"),build_script=c.sha(Path(__file__)))
 complete=folder/"complete.json"
 if complete.exists() and sim.exists() and json.loads(complete.read_text())["key"]==json.loads(json.dumps(key)):return sim,folder
 obs=monitor(config,folder,mode)
 dram=folder/"dramsim";dram.mkdir(exist_ok=True)
 for p in (c.CY/"tools/DRAMSim2").iterdir():
  if p.is_file() and (p.suffix in (".h",".a",".so") or ".so." in p.name):shutil.copy2(p,dram/p.name)
 sim.parent.mkdir(exist_ok=True)
 cmd=["make","-f",c.CY/"sims/verilator/Makefile","-j1",f"base_dir={c.CY}",f"sim_dir={sim.parent}",
  f"CONFIG={cls}","CONFIG_PACKAGE=roundedaccuracy",f"GENERATOR_CLASSPATH={generator}",f"TAPEOUT_CLASSPATH={c.TAPEOUT}",
  f"dramsim_dir={dram}",f"dramsim_lib={dram}/libdramsim.a","SBT=/bin/false","CHIPYARD_SCALA_SOURCES=",
  "CHIPYARD_VLOG_SOURCES=","TAPEOUT_SCALA_SOURCES=","TAPEOUT_VLOG_SOURCES=","SCALA_BUILDTOOL_DEPS=","SBT_SOURCES=",
  "NUMACTL=0",f"EXTRA_SIM_SOURCES={obs} {c.ROOT}/retirement.cpp","-o",c.TAPEOUT,"default"]
 print("BUILD",config,mode,flush=True)
 c.run(cmd,sim.parent,folder/"build.log")
 c.save(complete,dict(key=key,simulator_sha256=c.sha(sim)))
 return sim,folder
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--config",nargs=4,type=int,default=[8,4,4,8]);p.add_argument("--mode",default="unscaled",choices=["scaled","unscaled"])
 a=p.parse_args();print(build(tuple(a.config),a.mode),flush=True)
