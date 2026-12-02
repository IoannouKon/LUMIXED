#!/usr/bin/env python3
"""One resumable lane variant; identical original ID8 firmware/operands."""
from pathlib import Path
import os,json,csv,subprocess,re,gzip,shutil,time,hashlib,argparse,importlib.util,sys
import common as c
ROOT=c.ROOT;BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
sys.path.append(str(OLD));from metrics import metrics,np
BASE_ROWS={f"B8_RF4_YS4_ID8_scaled_W{r['W']}_{r['projection']}":r for r in csv.DictReader((ROOT/'baselines/lane4_projection_cycles.csv').open())}
def observation(lanes):
 reserved=','.join(f'dma.outstanding_{i}' for i in reversed(range(8)))
 returned=','.join(f'dma.responseValid_{i}' for i in reversed(range(8)))
 return '''
module PublicationLaneObserver(input clock,reset,input [2:0] state,input read_on,input [31:0] column,columns,input ready,issue,can_issue,empty,pending,out_valid,first,input [3:0] mask,input [7:0] reserved,returned);
import "DPI-C" function void publication_lane_tick(input int unsigned state,read_on,column,columns,ready,issue,can_issue,empty,pending,out_valid,first,mask,reserved,responses,lanes);
always @(posedge clock) if(!reset) publication_lane_tick(int'(state),int'(read_on),column,columns,int'(ready),int'(issue),int'(can_issue),int'(empty),int'(pending),int'(out_valid),int'(first),int'(mask),$countones(reserved),$countones(returned),'''+str(lanes)+''');
endmodule
bind LUMIXEDExample PublicationLaneObserver lane_observer(.clock(clock),.reset(reset),.state(state),.read_on(READ_ON),.column(w_idx),.columns(cout_reg),.ready(select_buff_idx ? buffers_mode_1 : buffers_mode_0),.issue(selectionIssue),
.can_issue(groupEngine.io_canIssue),.empty(groupEngine.io_empty),.pending(groupWritePending),.out_valid(groupEngine.io_out_valid),.first(groupEngine.io_out_bits_first),.mask(groupEngine.io_out_bits_rowMask),
.reserved({'''+reserved+'''}),.returned({'''+returned+'''}));
'''
def build(lanes):
 spec=importlib.util.spec_from_file_location('frozen_build',OLD/'build.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 jar=ROOT/'cache/configuration/generator.jar';child=ROOT/'build'/f'GS{lanes}';child.mkdir(parents=True,exist_ok=True)
 cpp=(OLD/'retirement.cpp').read_bytes()+b'\n'+(ROOT/'lane_observation.cpp').read_bytes()
 if not (child/'retirement.cpp').exists() or (child/'retirement.cpp').read_bytes()!=cpp:(child/'retirement.cpp').write_bytes(cpp)
 m.jar=lambda:jar;m.name=lambda config,mode:f'GroupLane{lanes}'
 original=m.monitor
 def monitor(config,folder,mode):
  path=original(config,folder,mode);path.write_text(path.read_text()+observation(lanes));return path
 m.monitor=monitor
 try:
  c.ROOT=child
  sim,folder=m.build((8,4,4,8),'scaled')
 finally:c.ROOT=ROOT
 c.save(ROOT/f'manifests/GS{lanes}.json',dict(simulator_sha256=c.sha(sim),build=json.loads((folder/'complete.json').read_text()),folder=str(folder),observer_cpp_sha256=c.sha(ROOT/'lane_observation.cpp'),observer_sv_sha256=c.sha(folder/'observer.sv')))
 return sim
def preserve_attempt(folder):
 target=ROOT/'raw/attempts'/f'{folder.name}_{time.time_ns()}';target.parent.mkdir(parents=True,exist_ok=True);folder.rename(target)
def main():
 p=argparse.ArgumentParser();p.add_argument('--lanes',type=int,choices=[1,2],required=True);a=p.parse_args();lanes=a.lanes
 sim=build(lanes);replay=OLD/'cache/replay'
 for bits in [8,4,2]:
  for shape in ['Q','K_V','O','GATE_UP','DOWN']:
   prior=f'B8_RF4_YS4_ID8_scaled_W{bits}_{shape}';case=f'GS{lanes}_W{bits}_{shape}';baseline=BASE_ROWS[prior]
   src=OLD/'runs/main'/prior;m=json.loads((src/'result.json').read_text())['metadata']
   signature=dict(simulator=c.sha(sim),firmware=c.sha(src/'test.riscv'),replay=c.sha(replay),baseline_output=baseline['output_sha256'],lane_count=lanes)
   assert signature['firmware']==baseline['elf_sha256']
   assert all(m[k]==baseline[z] for k,z in [('input_sha256','input_sha256'),('weights_sha256','weights_sha256'),('expected_sha256','reference_sha256'),('scales_sha256','scales_sha256')])
   folder=ROOT/'raw'/case
   if folder.exists():
    valid=False
    try:
     old=json.loads((folder/'result.json').read_text())
     valid=old['cache_key']==signature and old['simulator_exit']==0 and old['arithmetic_mismatches']==0 and c.sha(folder/'output.bin')==old['output_sha256'] and (folder/'retirement.bin.gz').exists()
    except (OSError,ValueError,KeyError):pass
    if valid:continue
    preserve_attempt(folder)
   folder.mkdir(parents=True);trace=folder/'retirement.bin'
   env=c.environment();env.update(LUMIXED_TRACE_PATH=str(trace),LUMIXED_LANE_STATS=str(folder/'bottlenecks.json'))
   cmd=list(map(str,[sim,'+permissive','+max-cycles=1000000000',f'+loadmem={src}/test.riscv','+permissive-off',src/'test.riscv']))
   c.save(folder/'simulation.command.json',dict(arguments=cmd,environment={k:env[k] for k in ['LUMIXED_TRACE_PATH','LUMIXED_LANE_STATS']}))
   print('RUN',case,flush=True);start=time.monotonic()
   with (folder/'simulator.log').open('wb') as out:r=subprocess.run(cmd,cwd=folder,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=5400)
   raw=(folder/'simulator.log').read_bytes();assert r.returncode==0,(case,r.returncode)
   assert b'BENCH_GUARDS PASS' in raw and b'BENCH_END' in raw
   mark=re.search(rb'BENCH_BINARY (\d+)\n',raw);assert mark and int(mark[1])==m['R']*m['N']*4
   payload=raw[mark.end():mark.end()+int(mark[1])];(folder/'output.bin').write_bytes(payload)
   check=subprocess.run([str(replay),str(trace),str(folder/'retirement_reference.bin'),str(m['R']),str(m['N']),'1'],capture_output=True,text=True,check=True)
   arithmetic=json.loads(check.stdout);assert arithmetic['arithmetic_bit_mismatches']==0 and (folder/'retirement_reference.bin').read_bytes()==payload
   numeric,_=metrics(folder/'output.bin',src/'expected.bin');baseline_numeric,_=metrics(folder/'output.bin',BASE/'raw/rocket'/prior/'output.bin')
   counters={k.decode():int(v) for k,v in re.findall(rb'(\w+)=(\d+)',re.search(rb'BENCH_CYCLES ([^\n]+)',raw)[1])}
   assert counters['total']==sum(counters[k] for k in ['load_x','generate_brams','load_w_and_select','store_o'])
   obs=json.loads((folder/'bottlenecks.json').read_text());s=obs['state_cycles']
   assert s[2]+s[7]==counters['load_x'] and s[3]==counters['generate_brams'] and s[4]==counters['load_w_and_select'] and s[5]==counters['store_o']
   assert obs['combined_cycles']==sum(obs[k] for k in ['selection_issue_cycles','dma_only_wait','group_credit_only_wait','joint_dma_group_wait','group_drain_cycles','other_tail_cycles','other_blocked_cycles'])
   assert obs['logical_row_updates']==arithmetic['retirement_steps']
   assert obs['contribution_rows']==lanes*obs['contribution_batches']
   with trace.open('rb') as i,gzip.open(folder/'retirement.bin.gz','wb',compresslevel=1) as o:shutil.copyfileobj(i,o)
   trace.unlink()
   c.save(folder/'numerical.json',dict(arithmetic=arithmetic,versus_exact=numeric,versus_lane4=baseline_numeric))
   c.save(folder/'result.json',dict(case=case,baseline_case=prior,GROUP_SCALE_YS=lanes,W=bits,projection=shape,R=m['R'],K=m['K'],N=m['N'],group_size=m['G'],occurrences=int(baseline['occurrences']),simulator_exit=0,arithmetic_mismatches=0,retirement_steps=arithmetic['retirement_steps'],cache_key=signature,input_sha256=m['input_sha256'],weights_sha256=m['weights_sha256'],scales_sha256=m['scales_sha256'],reference_sha256=m['expected_sha256'],firmware_sha256=signature['firmware'],output_sha256=hashlib.sha256(payload).hexdigest(),output_matches_baseline=hashlib.sha256(payload).hexdigest()==baseline['output_sha256'],unexpected_nan=numeric['unexpected_nan'],unexpected_inf=numeric['unexpected_inf'],relative_l2_vs_exact=numeric['relative_l2'],max_abs_vs_exact=numeric['max_abs'],wall_seconds=time.monotonic()-start,**counters,**obs))
   print('COMPLETE',case,counters['total'],flush=True)
if __name__=='__main__':main()
