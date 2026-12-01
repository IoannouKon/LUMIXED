from pathlib import Path
import os,json,re,shlex,subprocess
import common as c
ROOT=c.ROOT;OLD=Path(os.environ['ACCURACY_ROOT'])
source=OLD/'runs/main/B8_RF4_YS4_ID8_unscaled_W8_Q';elf=source/'test.riscv'
prior=json.loads((ROOT/'rocket_full_shape_control.json').read_text())
for mode in ['exact','rounded']:
 if mode=='exact':
  gen=next(p for p in (ROOT/'build/exact/sim/generated-src').glob('*/chipyard.harness.*') if p.is_dir())
  log=ROOT/'cache/exact_rocket_build.log'
 else:
  base=OLD/'build/B8_RF4_YS4_unscaled'
  gen=next(p for p in (base/'sim/generated-src').glob('*/chipyard.harness.*') if p.is_dir())
  log=base/'build.log'
 header=(gen/'VTestDriver___024root.h').read_text()
 prefix=next(n for n in re.findall(r'(\w+MatMul_LUMIXED_example__DOT__)state;',header) if n.startswith('TestDriver__'))
 def field(s):
  name=prefix+s
  return 'r->'+name if name+';' in header else '0'
 fields={'state':field('state'),'k':field('i_w_start'),'column':field('w_idx'),'loaded_columns':field('w_count'),'issue':field('selectionIssue'),'live':'('+ '|'.join(field('selectionValid_'+str(i)) for i in range(4))+')','pending':field('roundedPending'),'buffer_ready':'('+field('select_buff_idx')+'?'+field('buffers_mode_1')+':'+field('buffers_mode_0')+')','d_valid':field('_dma_io_d_valid'),'outstanding':'('+ '+'.join(field('dma__DOT__outstanding_'+str(i)) for i in range(8))+')','response_ready':'('+ '+'.join(field('dma__DOT__responseValid_'+str(i)) for i in range(8))+')'}
 serial=next((n for n in re.findall(r'(\w+serial_tl_0_in_auto_tl_out_a_valid);',header) if n.startswith('TestDriver__')),'')
 fields['serial_tl_valid']='r->'+serial if serial else '0'
 for pc in ['PC_loadX','PC_Generate','PC_loadW','PC_Select','PC_storeO','PC_loadW_and_Select']:fields[pc]=field(pc)
 work=ROOT/'cache/timing_trace_models'/mode;work.mkdir(parents=True,exist_ok=True)
 main=(gen/'VTestDriver__main.cpp').read_text()
 main=main.replace('#include "VTestDriver.h"','#include "VTestDriver.h"\n#include "VTestDriver___024root.h"\n#include <cstdio>\n#include <cstdlib>')
 setup='FILE*f=std::fopen(std::getenv("CONTROLLER_TRACE"),"wb");char buffer[1<<20];std::setvbuf(f,buffer,_IOFBF,sizeof(buffer));std::fprintf(f,"cycle,'+','.join(fields)+'\\n");bool previous_clock=false;unsigned long long cycle=0;'
 main=main.replace('    // Simulate until $finish',setup+'\n    // Simulate until $finish')
 formatter='%llu,'+','.join(['%llu']*len(fields))+'\\n'
 vals=', '.join('(unsigned long long)('+expr+')' for expr in fields.values())
 sample='auto*r=topp->rootp;bool clk=r->TestDriver__DOT__clock;if(clk&&!previous_clock){++cycle;if('+field('state')+'!=0)std::fprintf(f,"'+formatter+'",cycle,'+vals+');}previous_clock=clk;'
 main=main.replace('        topp->eval();','        topp->eval();\n'+sample)
 main=main.replace('    return 0;','    std::fclose(f);return 0;')
 cpp=work/'trace_main.cpp';cpp.write_text(main)
 lines=[s for s in log.read_text().splitlines() if ' VTestDriver__ALL.a ' in s and ' -o ' in s and ' -c ' not in s]
 link=shlex.split(lines[-1]);compiler=link[0]
 obj=work/'trace_main.o';inc=c.CY/'.conda-env/share/verilator/include'
 c.run([compiler,'-O3','-std=c++17','-fcoroutines','-DVL_TIME_CONTEXT',f'-I{gen}',f'-I{inc}',f'-I{inc}/vltstd','-c',str(cpp),'-o',str(obj)],gen,work/'compile.log')
 link.insert(1,str(obj));link[link.index('-o')+1]=str(work/'simulator')
 c.run(link,gen,work/'link.log')
 folder=ROOT/'raw/rocket_timing_trace'/mode;folder.mkdir(parents=True,exist_ok=True)
 env=c.environment();env['CONTROLLER_TRACE']=str(folder/'controller.csv');env['LUMIXED_TRACE_PATH']='/dev/null'
 cmd=list(map(str,[work/'simulator','+permissive','+max-cycles=1000000000',f'+loadmem={elf}','+permissive-off',elf]))
 c.save(folder/'simulation.command.json',dict(arguments=cmd,environment={'CONTROLLER_TRACE':str(folder/'controller.csv'),'LUMIXED_TRACE_PATH':'/dev/null'}))
 print('TIMING TRACE RUN',mode,flush=True)
 with (folder/'simulation.log').open('wb') as out:subprocess.run(cmd,cwd=folder,env=env,stdout=out,stderr=subprocess.STDOUT,check=True)
 data=(folder/'simulation.log').read_bytes();counters={k.decode():int(v) for k,v in re.findall(rb'(\w+)=(\d+)',re.search(rb'BENCH_CYCLES ([^\n]+)',data)[1])}
 c.save(folder/'counters.json',counters)
 assert counters==prior[mode],(mode,counters,prior[mode])
 print('TIMING TRACE REPRODUCED',mode,counters['total'],flush=True)
