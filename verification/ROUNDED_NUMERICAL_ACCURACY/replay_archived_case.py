#!/usr/bin/env python3
"""Plan or explicitly replay one archived accelerator case; write only cache/."""
import argparse,json,os,subprocess
from pathlib import Path
import common as c
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--case",required=True);ap.add_argument("--run",action="store_true");args=ap.parse_args()
 folder=(c.ROOT/args.case).resolve();assert folder.is_relative_to(c.ROOT/"runs")
 v=json.loads((folder/"result.json").read_text())
 assert v["metadata"].get("simulation_scope")=="accelerator-only unchanged RTL including DMA"
 cfg=f"B{v['B']}_RF{v['RF']}_YS{v['YS']}_{v['mode']}"
 cmd=json.loads((c.ROOT/"build"/cfg/"direct/build.command.json").read_text())
 prefix=next(x for x in cmd if x.endswith("/accelerator_driver.cpp")).removesuffix("/accelerator_driver.cpp")
 def relocate(x):return str(c.ROOT)+x[len(prefix):] if x.startswith(prefix) else x
 work=c.ROOT/"cache/isolated-replay"/folder.name;work.mkdir(parents=True,exist_ok=True)
 cmd=list(map(relocate,cmd));cmd[cmd.index("--Mdir")+1]=str(work/"obj")
 for x in cmd:
  if x.endswith((".sv",".v",".cpp")):assert Path(x).exists(),x
 sim=list(map(relocate,json.loads((folder/"simulation.command.json").read_text())));sim[0]=str(work/"obj/VAccuracy")
 trace=work/"retirement.bin";log=work/"verilator.raw.log"
 plan=dict(build_command=cmd,simulation_command=sim,working_directory=str(work),environment={"LUMIXED_TRACE_PATH":str(trace)},stdout_stderr=str(log),expected_output_sha256=v["output_sha256"],execution_requested=args.run)
 c.save(work/"reproduction.command.json",plan);print(json.dumps(plan,indent=2))
 if args.run:
  with (work/"build.log").open("wb") as out:subprocess.run(cmd,cwd=work,stdout=out,stderr=subprocess.STDOUT,check=True)
  env=os.environ.copy();env["LUMIXED_TRACE_PATH"]=str(trace)
  with log.open("wb") as out:subprocess.run(sim,cwd=work,env=env,stdout=out,stderr=subprocess.STDOUT,check=True)
if __name__=="__main__":main()
