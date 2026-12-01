#!/usr/bin/env python3
"""Frozen-source ID16 Rocket sweep, using the exact ID8 firmware/operand bytes."""
from pathlib import Path
import os,json,csv,subprocess,re,gzip,shutil,time,hashlib,argparse,importlib.util,sys
import common as c
ROOT=c.ROOT;OLD=Path(os.environ['ACCURACY_ROOT'])
BASE=Path(os.environ['ID8_ROOT']);sys.path.append(str(OLD))
from metrics import metrics,np
BASE_ROWS={f"B{r['B']}_RF{r['RF']}_YS{r['YS']}_ID8_{'scaled' if r['scaling']=='ON' else 'unscaled'}_W{r['W']}_{r['projection']}":r for r in csv.DictReader((ROOT/'baselines/rounded_publication_cycles.csv').open())}
def observer():
 outstanding=','.join(f'dma.outstanding_{i}' for i in reversed(range(16)))
 responses=','.join(f'dma.responseValid_{i}' for i in reversed(range(16)))
 return '''\n// Simulation-only read-only DMA observer.
module PublicationDmaObserver(input clock,reset,input [2:0] state,input read_on,input [31:0] column,columns,input ready,issue,input [15:0] reserved,responses,input requested,accepted,a_valid,a_ready,d_valid,consumed);
import "DPI-C" function void publication_dma_tick(input int unsigned state,read_on,column,columns,ready,issue,reserved,responses,requested,accepted,a_valid,a_ready,d_valid,consumed);
always @(posedge clock) if(!reset) publication_dma_tick(int'(state),int'(read_on),column,columns,int'(ready),int'(issue),$countones(reserved),$countones(responses),int'(requested),int'(accepted),int'(a_valid),int'(a_ready),int'(d_valid),int'(consumed));
endmodule
bind LUMIXEDExample PublicationDmaObserver publication_dma_observer(.clock(clock),.reset(reset),.state(state),.read_on(READ_ON),.column(w_idx),.columns(cout_reg),.ready(select_buff_idx ? buffers_mode_1 : buffers_mode_0),.issue(selectionIssue),
.reserved({'''+outstanding+'''}),.responses({'''+responses+'''}),.requested(dma.io_valid),.accepted(dma.io_a_fire),.a_valid(dma.auto_out_a_valid),.a_ready(dma.auto_out_a_ready),.d_valid(dma.auto_out_d_valid),.consumed(dma.io_d_valid));
'''
def build(b,rf,ys,mode):
 spec=importlib.util.spec_from_file_location('frozen_accuracy_build',OLD/'build.py')
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 jar=ROOT/'cache/configuration/generator.jar'
 module.jar=lambda:jar
 module.name=lambda config,mode:f'ID16B{config[0]}RF{config[1]}YS{config[2]}{mode.title()}'
 original_monitor=module.monitor
 def monitor(config,folder,mode):
  path=original_monitor(config,folder,mode);path.write_text(path.read_text()+observer());return path
 module.monitor=monitor
 combined=(OLD/'retirement.cpp').read_bytes()+b'\n'+(ROOT/'dma_observation.cpp').read_bytes()
 if not (ROOT/'retirement.cpp').exists() or (ROOT/'retirement.cpp').read_bytes()!=combined:(ROOT/'retirement.cpp').write_bytes(combined)
 sim,folder=module.build((b,rf,ys,16),mode)
 c.save(ROOT/f'manifests/B{b}_RF{rf}_YS{ys}_{mode}.json',dict(simulator_sha256=c.sha(sim),build=json.loads((folder/'complete.json').read_text()),observer_cpp_sha256=c.sha(ROOT/'dma_observation.cpp'),observer_sv_sha256=c.sha(folder/'observer.sv')))
 return sim
def main():
 p=argparse.ArgumentParser();p.add_argument('--worker',choices=['A','B'],required=True);a=p.parse_args()
 b,rf,ys=(8,4,4) if a.worker=='A' else (8,8,2)
 replay=OLD/'cache/replay';assert replay.exists()
 for mode in ['unscaled','scaled']:
  sim=build(b,rf,ys,mode)
  for bits in [8,4,2]:
   for shape in ['Q','K_V','O','GATE_UP','DOWN']:
    case=f'B{b}_RF{rf}_YS{ys}_ID16_{mode}_W{bits}_{shape}'
    prior=case.replace('_ID16_','_ID8_');baseline=BASE_ROWS[prior]
    src=OLD/'runs/main'/prior;m=json.loads((src/'result.json').read_text())['metadata']
    assert c.sha(src/'test.riscv')==baseline['elf_sha256']
    assert all(m[key]==baseline[other] for key,other in [('input_sha256','input_sha256'),('weights_sha256','weights_sha256'),('expected_sha256','reference_sha256')])
    assert (m.get('scales_sha256') or '')==(baseline['scales_sha256'] or '')
    folder=ROOT/'raw'/case;folder.mkdir(parents=True,exist_ok=True)
    if (folder/'result.json').exists():continue
    print('ID16 RUN',a.worker,case,flush=True)
    trace=folder/'retirement.bin';env=c.environment()
    env['LUMIXED_TRACE_PATH']=str(trace);env['LUMIXED_DMA_STATS']=str(folder/'dma_observation.json')
    cmd=list(map(str,[sim,'+permissive','+max-cycles=1000000000',f'+loadmem={src}/test.riscv','+permissive-off',src/'test.riscv']))
    c.save(folder/'simulation.command.json',dict(arguments=cmd,environment={k:env[k] for k in ['LUMIXED_TRACE_PATH','LUMIXED_DMA_STATS']}))
    start=time.monotonic()
    with (folder/'simulator.log').open('wb') as out:result=subprocess.run(cmd,cwd=folder,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=5400)
    elapsed=time.monotonic()-start;raw=(folder/'simulator.log').read_bytes()
    assert result.returncode==0,(case,result.returncode)
    assert b'BENCH_GUARDS PASS' in raw and b'BENCH_END' in raw
    marker=re.search(rb'BENCH_BINARY (\d+)\n',raw);assert marker and int(marker[1])==m['R']*m['N']*4
    payload=raw[marker.end():marker.end()+m['R']*m['N']*4];(folder/'output.bin').write_bytes(payload)
    check=subprocess.run([str(replay),str(trace),str(folder/'retirement_reference.bin'),str(m['R']),str(m['N']),str(int(mode=='scaled'))],capture_output=True,text=True,check=True)
    arithmetic=json.loads(check.stdout);assert arithmetic['arithmetic_bit_mismatches']==0
    assert (folder/'retirement_reference.bin').read_bytes()==payload
    numeric,_=metrics(folder/'output.bin',src/'expected.bin')
    id8_numeric,_=metrics(folder/'output.bin',BASE/'raw/rocket'/prior/'output.bin')
    counters={k.decode():int(v) for k,v in re.findall(rb'(\w+)=(\d+)',re.search(rb'BENCH_CYCLES ([^\n]+)',raw)[1])}
    assert counters['total']==sum(counters[k] for k in ['load_x','generate_brams','load_w_and_select','store_o'])
    obs=json.loads((folder/'dma_observation.json').read_text());states=obs['state_cycles']
    assert states[2]+states[7]==counters['load_x'] and states[3]==counters['generate_brams'] and states[4]==counters['load_w_and_select'] and states[5]==counters['store_o'],(case,obs,counters)
    assert obs['combined_cycles']==sum(obs[k] for k in ['selection_issue_cycles','dma_weight_buffer_wait_cycles','selection_tail_cycles','other_selection_blocked_cycles'])
    with trace.open('rb') as i,gzip.open(folder/'retirement.bin.gz','wb',compresslevel=1) as o:shutil.copyfileobj(i,o)
    trace.unlink()
    c.save(folder/'numerical.json',dict(arithmetic=arithmetic,versus_exact=numeric,versus_id8=id8_numeric))
    c.save(folder/'result.json',dict(case=case,baseline_case=prior,B=b,RF=rf,YS=ys,DMA_ID=16,R=m['R'],K=m['K'],N=m['N'],W=bits,scaling='ON' if mode=='scaled' else 'OFF',group_size=m['G'],occurrences=int(baseline['occurrences']),simulator_exit=0,arithmetic_mismatches=0,retirement_steps=arithmetic['retirement_steps'],input_sha256=m['input_sha256'],weights_sha256=m['weights_sha256'],scales_sha256=m.get('scales_sha256'),reference_sha256=m['expected_sha256'],firmware_sha256=baseline['elf_sha256'],simulator_sha256=c.sha(sim),output_sha256=hashlib.sha256(payload).hexdigest(),output_matches_id8=hashlib.sha256(payload).hexdigest()==baseline['output_sha256'],relative_l2_vs_exact=numeric['relative_l2'],max_abs_vs_exact=numeric['max_abs'],unexpected_nan=numeric['unexpected_nan'],unexpected_inf=numeric['unexpected_inf'],wall_seconds=elapsed,**counters,**obs))
    print('ID16 COMPLETE',a.worker,case,counters['total'],'ID8',baseline['total'],'wait',obs['dma_weight_buffer_wait_cycles'],flush=True)
 print('ID16 WORKER DONE',a.worker,flush=True)
if __name__=='__main__':main()
