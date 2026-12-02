#!/usr/bin/env python3
"""Two genuine FP32 x signed W8 Gemmini builds; stock gate and actual Verilator."""
import argparse,csv,fcntl,hashlib,importlib.util,json,math,os,re,shutil,struct,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor,as_completed
sys.dont_write_bytecode=True
from pathlib import Path
HERE=Path(__file__).resolve().parent;CY=HERE.parents[3]
OUT=Path(os.environ.get('GEMMINI_EDITED_RESULTS_DIR',str(CY/'generators/LUMIXED/verification/GEMMINI_EDITED_QWEN_W8'))).resolve()
WORK=Path('/tmp/gemmini-edited-115');TOOLS=Path('/home/kioannou/chipyard_1.13.0/.conda-env')
RUNTIME=Path('/tmp/lumixed-1.15-validation/soft-runtime/riscv64-unknown-elf/lib')
SHAPES=[('Q',1024,2048,28),('K_V',1024,1024,56),('O',2048,1024,28),('GATE_UP',1024,3072,56),('DOWN',3072,1024,28)]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def csvout(p,rows):
 if rows:
  with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def run(cmd,log,env,cwd=CY,timeout=None):
 log.parent.mkdir(parents=True,exist_ok=True);save(log.with_suffix('.command.json'),list(map(str,cmd)))
 with log.open('wb') as f:r=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
 if r.returncode:raise RuntimeError(f'Exit {r.returncode}: {log}\n'+log.read_bytes()[-1800:].decode(errors='replace'))
def environment():
 e=os.environ.copy();e.pop('USE_CHISEL7',None)
 e.update(RISCV=str(TOOLS/'riscv-tools'),PATH=f'/home/kioannou/.local/opt/firtool-1.75.0/bin:{TOOLS}/bin:{TOOLS}/riscv-tools/bin:'+e.get('PATH',''),LD_LIBRARY_PATH=f'{TOOLS}/lib:{TOOLS}/riscv-tools/lib:'+e.get('LD_LIBRARY_PATH',''),JAVA_TOOL_OPTIONS='-Xmx8G -Xss8M -XX:ActiveProcessorCount=2 -Djava.io.tmpdir=/tmp/gem115j',XDG_RUNTIME_DIR='/tmp/gem115j',SBT_OPTS='-Dsbt.ivy.home=/home/kioannou/.ivy2 -Dsbt.global.base=/home/kioannou/.sbt -Dsbt.boot.directory=/home/kioannou/.sbt/boot -Dsbt.supershell=false -Dsbt.server.forcestart=false -Dsbt.task.cpus=2')
 return e

def build(config,env):
 WORK.mkdir(parents=True,exist_ok=True);Path('/tmp/gem115j').mkdir(exist_ok=True)
 path=WORK/f'simulator-{config}'
 run(['make','-C',CY/'sims/verilator','-j2',f'CONFIG={config}','NUMACTL=0',f'CLASSPATH_CACHE={WORK}/classpath',f'gen_dir={WORK}/generated-src',f'sim={path}'],WORK/f'build_{config}.log',env)
 return path

def refmodule():
 p=CY/'generators/LUMIXED/software/tests/src/prepare_test_vectors.py';s=importlib.util.spec_from_file_location('fp32math',p);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m);return m

def inputs(case,k,n,directed=False):
 root=HERE/'cache'/case;root.mkdir(parents=True,exist_ok=True)
 if directed:
  # FP32 ulps and subnormals cannot be faithfully converted to FP16.
  xb=struct.pack('<IIII',0x3f800001,1,0x007fffff,0xbf800001);wbytes=bytes([127,128,1,0]);k,n=1,4
 else:
  sk,sn=(1024,1024) if k<1024 else (k,n)
  old=CY/f'generators/LUMIXED/software/QWEN_VERIFY/cache/synthetic_qwen_shapes_R4/Q8_0/R4_K{sk}_N{sn}'
  xx=(old/'activations.f32.bin').read_bytes();wc=(old/'weights.lumixed.sint.bin').read_bytes()
  xb=b''.join(xx[r*sk*4:r*sk*4+k*4] for r in range(4))
  # Only layout changes: LUMIXED column-major W8 -> Gemmini row-major W8.
  wbytes=bytes(wc[j*sk+i] for i in range(k) for j in range(n))
  if k>=1024:
   archived=list(csv.DictReader((CY/'generators/LUMIXED/verification/QWEN_RESULTS_UNSCALED/matmul_stage_cycles.csv').open()))
   match=next(r for r in archived if r['projection']==case and r['weight_bits']=='8')
   assert sha(old/'activations.f32.bin')==match['input_sha256'] and sha(old/'weights.lumixed.sint.bin')==match['weights_sha256']
  save(root/'layout_equivalence.json',dict(activation_source=str(old/'activations.f32.bin'),weight_source=str(old/'weights.lumixed.sint.bin'),original_activation_sha256=sha(old/'activations.f32.bin'),original_column_major_weight_sha256=sha(old/'weights.lumixed.sint.bin'),numerical_values_unchanged=True,conversion='W[k,n] row-major byte = original_column_major[n*K+k]'))
 (root/'x.bin').write_bytes(xb);(root/'w.bin').write_bytes(wbytes)
 return root,xb,wbytes

def verify(xb,wb,output,k,n,ref,directed=False):
 x=[ref.fp_fixed(v[0],32) for v in struct.iter_unpack('<I',xb)];w=[b-256 if b>=128 else b for b in wb];got=[v[0] for v in struct.iter_unpack('<I',output)]
 assert len(got)==4*n
 exact=[];details=[];ma=mr=rmse=0.;mu=matches=accepted=0
 operations=3*k+2;den=(1<<24)-operations
 def order(v):return (~v&0xffffffff) if v>>31 else v|0x80000000
 for r in range(4):
  for c in range(n):
   terms=[x[r*k+i]*w[i*n+c] for i in range(k)];value=sum(terms);abs_sum=sum(abs(v) for v in terms)
   target=ref.fixed_to_fp32_bits(value,149);bits=got[r*n+c];fv=struct.unpack('<f',struct.pack('<I',bits))[0]
   finite=math.isfinite(fv)
   if finite:
    actual=ref.fp_fixed(bits,32);error=abs(actual-value)
    good=(error-operations)*den<=operations*abs_sum
    if directed:
     # K=1: reference includes RNE product and +0, equal to RNE exact for these values.
     good=bits==target
    a=error/(1<<149);relative=a/abs(value/(1<<149)) if value else None
    ma=max(ma,a);mr=max(mr,relative or 0.);rmse+=a*a;mu=max(mu,abs(order(bits)-order(target)))
   else:good=False;a=relative=None
   matches+=bits==target;accepted+=bool(good);exact.append(target)
   details.append(dict(index=r*n+c,hw_bits=f'{bits:08x}',exact_rne_bits=f'{target:08x}',pass_value=bool(good),absolute_error_vs_real=a,relative_error_vs_real=relative,ulp_vs_rne=abs(order(bits)-order(target)),finite=finite))
 return dict(elements=4*n,accepted=accepted,exact_bit_matches=matches,max_absolute_error=ma,max_relative_error=mr,rmse=math.sqrt(rmse/(4*n)),max_ulp_error=mu,result='PASS' if accepted==4*n else 'FAIL',acceptance='Exact bits for directed K=1; otherwise predeclared gamma_(3K+2) bound against exact-real sum'),details,struct.pack('<'+'I'*len(exact),*exact)

def execute(dim,sim,name,k,n,count,env,ref,directed=False,stock=False):
 mode='stock' if stock else 'edited';folder=OUT/('smoke' if k<1024 else 'logs')/f'{mode}_{dim}x{dim}'/name;folder.mkdir(parents=True,exist_ok=True)
 data,xb,wb=inputs(name,k,n,directed)
 if stock:
  # Standard Gemmini receives ordinary FP32 x FP32, with the same integer values as FP32 weights.
  ww=bytes(wb);wb=b''.join(struct.pack('<f',float(v-256 if v>=128 else v)) for v in ww)
 else:ww=wb
 (folder/'x.bin').write_bytes(xb);(folder/'w.bin').write_bytes(wb)
 for src,dst in [(HERE/'harness.c','harness.c'),(HERE/'gemmini_edited.h','gemmini_edited.h')]:shutil.copyfile(src,folder/dst)
 (folder/'rocc-software/src').mkdir(parents=True,exist_ok=True);shutil.copyfile(HERE/'rocc-software/src/xcustom.h',folder/'rocc-software/src/xcustom.h')
 (folder/'include').mkdir(exist_ok=True)
 # Match the chosen hardware; generated source header preserved alongside this explicit harness header.
 params=f'#include <stdint.h>\n#define XCUSTOM_ACC 3\n#define GEMMINI_FP_INT 1\n#define GEMMINI_WEIGHT_BITS {32 if stock else 8}\n#define DIM {dim}\n#define BANK_NUM 4\n#define BANK_ROWS {32768//(4*dim*4) if not stock else 256*1024//(4*dim*4)}\n#define ACC_ROWS {4096//(dim*4) if not stock else 64*1024//(dim*4)}\n#define MAX_BYTES 64\n'
 (folder/'include/gemmini_params.h').write_text(params)
 asm=['.section .rodata.vectors,"a",@progbits','.balign 64','.global inputs','inputs:','.incbin "x.bin"','.balign 64','.global weights','weights:','.incbin "w.bin"','.section .note.GNU-stack,"",@progbits'];(folder/'vectors.S').write_text('\n'.join(asm)+'\n')
 cmd=[TOOLS/'riscv-tools/bin/riscv64-unknown-elf-gcc','-O2','-march=rv64imac_zicsr_zifencei','-mabi=lp64','-mcmodel=medany','-ffunction-sections','-fdata-sections','-fno-common','-fno-builtin-printf',f'-DR=4',f'-DK={k}',f'-DN={n}',f'-I{RUNTIME.parent}/include','-nostdlib','-static','harness.c','vectors.S','-Wl,--gc-sections',f'-Wl,-T,{RUNTIME}/htif.ld','-Wl,--start-group',RUNTIME/'libc.a',RUNTIME/'libgloss_htif.a','-lgcc','-Wl,--end-group','-o','test.riscv']
 row=dict(configuration=f'{mode}_{dim}x{dim}',projection=name,R=4,K=k,N=n,occurrences=count,result='FAIL')
 print('RUN',row['configuration'],name,4,k,n,flush=True)
 try:
  run(cmd,folder/'compile.log',env,folder)
  run([sim,'+permissive','+max-cycles=1000000000',f'+loadmem={folder}/test.riscv','+permissive-off',folder/'test.riscv'],folder/'verilator.raw.log',env,folder,7200)
  raw=(folder/'verilator.raw.log').read_bytes();mark=f'GEMMINI_BINARY {4*n*4}\n'.encode();pos=raw.index(mark)+len(mark);payload=raw[pos:pos+4*n*4]
  assert raw[pos+4*n*4:].startswith(b'\nGEMMINI_END\n') and b'GEMMINI_GUARDS PASS' in raw
  (folder/'output.bin').write_bytes(payload)
  metrics,details,expected=verify(xb,ww,payload,k,n,ref,directed)
  (folder/'expected_rne.bin').write_bytes(expected);save(folder/'verification.json',dict(metrics=metrics,values=details))
  cc=re.search(rb'GEMMINI_CYCLES invocation=(\d+) setup=(\d+) controller_active=(\d+) ld_only=(\d+) st_only=(\d+) ex_only=(\d+) ld_st=(\d+) ld_ex=(\d+) st_ex=(\d+) ld_st_ex=(\d+) execute_active=(\d+)',raw)
  keys=['invocation','setup','controller_active','ld_only','st_only','ex_only','ld_st','ld_ex','st_ex','ld_st_ex','execute_active'];cycles=dict(zip(keys,map(int,cc.groups())))
  assert cycles['controller_active']==sum(cycles[s] for s in ['ld_only','st_only','ex_only','ld_st','ld_ex','st_ex','ld_st_ex'])
  cycles['load_busy']=sum(cycles[s] for s in ['ld_only','ld_st','ld_ex','ld_st_ex'])
  cycles['store_busy']=sum(cycles[s] for s in ['st_only','ld_st','st_ex','ld_st_ex'])
  cycles['execute_busy']=sum(cycles[s] for s in ['ex_only','ld_ex','st_ex','ld_st_ex'])
  row.update(**metrics,cycles=cycles,simulator_exit=0,guards='PASS',input_sha256=sha(folder/'x.bin'),weight_sha256=sha(folder/'w.bin'),output_sha256=sha(folder/'output.bin'),simulator_sha256=sha(sim))
 except Exception as e:row['error']=str(e)
 save(folder/'result.json',row);print(row['result'],row.get('cycles',{}),row.get('error',''),flush=True);return row

def cached_execute(dim,sim,name,k,n,count,env,ref,directed=False,stock=False):
 mode='stock' if stock else 'edited';folder=OUT/('smoke' if k<1024 else 'logs')/f'{mode}_{dim}x{dim}'/name
 result=folder/'result.json'
 if result.exists():
  old=json.loads(result.read_text())
  _,xb,wb=inputs(name,k,n,directed)
  if stock:wb=b''.join(struct.pack('<f',float(v-256 if v>=128 else v)) for v in wb)
  valid=old.get('result')=='PASS' and old.get('simulator_exit')==0 and old.get('guards')=='PASS' and old.get('simulator_sha256')==sha(sim)
  valid=valid and (folder/'x.bin').read_bytes()==xb and (folder/'w.bin').read_bytes()==wb
  for key,path in [('input_sha256','x.bin'),('weight_sha256','w.bin'),('output_sha256','output.bin')]:valid=valid and old.get(key)==sha(folder/path)
  for path in ['harness.c','gemmini_edited.h']:valid=valid and sha(folder/path)==sha(HERE/path)
  if valid:
   print('REUSE verified unchanged inputs/simulator/harness/output',mode,dim,name,flush=True);return old
 return execute(dim,sim,name,k,n,count,env,ref,directed,stock)

def summarize():
 rows=[json.loads(p.read_text()) for p in (OUT/'logs').glob('*/*/result.json')]
 for r in rows:
  r.update(activation_bits=32,weight_bits=8,output_bits=32,group_scaling=False)
  check=OUT/'logs'/r['configuration']/r['projection']/'tiled_reference_verification.json'
  if check.exists():
   exact=json.loads(check.read_text())['summary'];r.update(tiled_fp32_exact_matches=exact['exact_tiled_fp32_matches'],tiled_fp32_mismatches=exact['mismatches'])
  c=r.get('cycles',{})
  for key,parts in [('load_busy',['ld_only','ld_st','ld_ex','ld_st_ex']),('store_busy',['st_only','ld_st','st_ex','ld_st_ex']),('execute_busy',['ex_only','ld_ex','st_ex','ld_st_ex'])]:
   if c:c[key]=sum(c[v] for v in parts)
 flat=[dict(**{k:v for k,v in r.items() if k!='cycles'},**r.get('cycles',{})) for r in rows]
 keys=sorted({k for r in flat for k in r})
 if flat:csvout(OUT/'matmul_cycles.csv',[{k:r.get(k,'') for k in keys} for r in flat])
 estimates=[]
 for dim in [4,8]:
  rr=[r for r in rows if r['configuration']==f'edited_{dim}x{dim}' and r['result']=='PASS']
  if len(rr)==5:estimates.append(dict(accelerator='Gemmini Edited',configuration=f'{dim}x{dim}_SP32_ACC4_ID16',arithmetic='FP32 x signed W8',estimated_196_projection_invocation_cycles=sum(r['occurrences']*r['cycles']['invocation'] for r in rr),estimated_196_projection_active_cycles=sum(r['occurrences']*r['cycles']['controller_active'] for r in rr)))
 csvout(OUT/'projection_estimates.csv',estimates)
 comparisons=[]
 for l in csv.DictReader((CY/'generators/LUMIXED/verification/QWEN_RESULTS_UNSCALED/total_cycles.csv').open()):
  if l['weight_bits']!='8':continue
  for g in estimates:comparisons.append(dict(lumixed=l['configuration'],gemmini=g['configuration'],lumixed_active_cycles=int(l['estimated_cycles']),gemmini_controller_active_cycles=g['estimated_196_projection_active_cycles'],gemmini_invocation_cycles=g['estimated_196_projection_invocation_cycles'],gemmini_active_div_lumixed=float(g['estimated_196_projection_active_cycles'])/int(l['estimated_cycles']),gemmini_invocation_div_lumixed=float(g['estimated_196_projection_invocation_cycles'])/int(l['estimated_cycles'])))
 csvout(OUT/'gemmini_vs_lumixed.csv',comparisons)
 individual=[]
 for l in csv.DictReader((CY/'generators/LUMIXED/verification/QWEN_RESULTS_UNSCALED/matmul_stage_cycles.csv').open()):
  if l['weight_bits']!='8':continue
  for g in rows:
   if g['result']=='PASS' and g['projection']==l['projection']:
    individual.append(dict(projection=g['projection'],lumixed=l['configuration'],gemmini=g['configuration'],lumixed_active_cycles=int(l['total']),gemmini_controller_active_cycles=g['cycles']['controller_active'],gemmini_invocation_cycles=g['cycles']['invocation'],gemmini_active_div_lumixed=g['cycles']['controller_active']/int(l['total']),gemmini_invocation_div_lumixed=g['cycles']['invocation']/int(l['total'])))
 csvout(OUT/'gemmini_vs_lumixed_matmuls.csv',individual)
 save(OUT/'status.json',dict(completed=len(rows),passed=sum(r['result']=='PASS' for r in rows),expected=10,exact_matches=sum(r.get('exact_bit_matches',0) for r in rows),exact_math_rne_matches=sum(r.get('exact_bit_matches',0) for r in rows),exact_tiled_fp32_matches=sum(r.get('tiled_fp32_exact_matches',0) for r in rows),tiled_fp32_mismatches=sum(r.get('tiled_fp32_mismatches',0) for r in rows),accepted_elements=sum(r.get('accepted',0) for r in rows),failures=[r for r in rows if r['result']!='PASS']))
 lines=['# Edited Gemmini FP32 x W8 Qwen-shaped measurements','',f"Full cases: {sum(r['result']=='PASS' for r in rows)}/10 PASS. No completion claimed until all ten pass.",'', 'Current optional GEMMINI_EDITED flag; default false. Genuine FP32 activation bits, signed W8 DRAM bytes, FP32 partial sums/output. WS, 4x4 or 8x8, SP32 KiB, ACC4 KiB, 64-bit DMA, 64-byte maximum transaction, 16 in-flight requests per DMA pool. Existing Gemmini read/write DMA engines retained. No mvin/acc scale units, bias or activation function. R=4.','', 'Edited PE contract: RNE32(RNE32(X*W)+partial), specialized 24x8 significand multiplier plus HardFloat AddRecFN. Accumulator combines tile partial sums in FP32. Acceptance was fixed before results: gamma_(3K+2)*sum(abs(XW)) + (3K+2)*2^-149; finite outputs/guards/exit mandatory. Exact-bit, error and ULP statistics vs single-rounded exact-real Python reference reported separately. This is not a claim of bit-identical LUMIXED arithmetic. See acceptance.txt and per-value verification.json.','', 'Invocation cycles use rdcycle around software configuration+HW loops+final fence. Setup measured separately. Controller-active cycles are the sum of seven exclusive MAIN_LD/ST/EX busy combinations; execute_active is an overlapping diagnostic. No overlapping counters added to invocation cycles. LUMIXED counts active FSM stages including stalls, not host configuration/loop gaps. Both Gemmini active and invocation comparisons are reported to expose boundary differences. No physical speedup without matching clock evidence.','', 'Input values match archived LUMIXED W8 synthetic GEMMs; only W column-major to row-major conversion performed. Original and converted hashes plus mapping are saved. Not actual model inference. Projection estimates = 28 Q + 56 KV + 28 O + 56 gate/up + 28 down; other inference ops excluded.','', '| Array | Invocation projection cycles | Controller-active projection cycles |','|---|---:|---:|']
 for g in estimates:lines.append(f"| {g['configuration']} | {g['estimated_196_projection_invocation_cycles']:,} | {g['estimated_196_projection_active_cycles']:,} |")
 lines += ['', 'Numerical results below distinguish mathematical-reference exact bits from acceptance under the predeclared FP32 rounding bound. A PASS requires every element within that bound, intact guards, a complete payload and simulator exit zero. Relative error excludes exact-zero reference values, for which absolute error is reported. No tolerance was tuned to the results.', '', '| Array | Shape | Result | Accepted / outputs | Exact bits | Max abs error | Max rel error | RMSE | Max ULP |', '|---|---|---|---:|---:|---:|---:|---:|---:|']
 for r in sorted(rows,key=lambda r:(r['configuration'],r['projection'])):
  lines.append(f"| {r['configuration']} | {r['R']}x{r['K']} x {r['K']}x{r['N']} | {r['result']} | {r.get('accepted',0)}/{r.get('elements',4*r['N'])} | {r.get('exact_bit_matches',0)} | {r.get('max_absolute_error','—')} | {r.get('max_relative_error','—')} | {r.get('rmse','—')} | {r.get('max_ulp_error','—')} |")
 lines += ['', '| Array | Projection | Invocation | Setup | Controller union | Load busy* | Store busy* | Execute busy* | PE execute active* |', '|---|---|---:|---:|---:|---:|---:|---:|---:|']
 for r in sorted(rows,key=lambda r:(r['configuration'],r['projection'])):
  c=r.get('cycles',{})
  if c:lines.append(f"| {r['configuration']} | {r['projection']} | {c['invocation']:,} | {c['setup']:,} | {c['controller_active']:,} | {c['load_busy']:,} | {c['store_busy']:,} | {c['execute_busy']:,} | {c['execute_active']:,} |")
 lines += ['', '*Busy/active counters overlap and must not be summed. The seven exclusive LD/ST/EX combinations are preserved in matmul_cycles.csv and raw logs. HTIF output transfer and Python verification occur after the measured interval.', '', '| LUMIXED configuration | LUMIXED W8 active projection cycles | Edited Gemmini array | Gemmini active / LUMIXED | Gemmini invocation / LUMIXED |', '|---|---:|---|---:|---:|']
 for r in comparisons:lines.append(f"| {r['lumixed']} | {r['lumixed_active_cycles']:,} | {r['gemmini']} | {r['gemmini_active_div_lumixed']:.5f} | {r['gemmini_invocation_div_lumixed']:.5f} |")
 lines += ['', 'Ratios below 1 mean fewer Gemmini cycles. These are cycle ratios, not physical speedups. Gemmini has separate read/write DMA pools (16 slots per pool) and up-to-64-byte transactions; LUMIXED uses its existing shared DMA source-ID pool. All configurations and measured-boundary differences remain explicit.', '', 'Both suites use the default SimDRAM mm_magic memory model: no +dramsim argument. DRAMSim2 is linked by the standard build but is not enabled. The completed-experiment files under logs/ include exact commands, raw Verilator output, test ELF, input/output bytes, expected single-rounded FP32 bytes, per-value Python verification, guards and hashes.', '', 'Smoke results (not included in the ten full GEMMs):', '', '| Array | Smoke | Result | Exact bits / outputs |','|---|---|---|---:|']
 for f in sorted((OUT/'smoke').glob('*/*/result.json')):
  r=json.loads(f.read_text());lines.append(f"| {r['configuration']} | {r['projection']} | {r['result']} | {r.get('exact_bit_matches',0)}/{r.get('elements',0)} |")
 lines += ['', 'Standalone emitted FPIntMac RTL: 21,296 vectors covering random FP32 values, product/addition rounding, subnormal/overflow/zero and NaN/Inf behavior. See mac_unit/verification.log; NaNs compare by IEEE class rather than a mandated payload. Stock flag-OFF smoke uses ordinary FP32 weights and is not an INT8 benchmark.', '', 'Reproduce on this server:', '', '```sh', f'cd {HERE}', 'python3 run_benchmark.py start', 'python3 run_benchmark.py status', '```', '', 'The runner builds all simulators before running at most two isolated tests on a two-core affinity mask at reduced priority. Valid existing results are reused only with matching simulator, inputs, output hashes, guards, successful exit and identical C harness. Source hashes are checked before every full test. Exact build/simulation/compile arguments are preserved in builds/ and each case directory.', '', 'Source state: Chipyard base c4cbf50c, upstream Gemmini 8c3f9923a44a2fe2c7930587be297d6d4f8c09ca plus the uncommitted optional port archived in sources/gemmini_port.patch. Build/tool/runtime/simulator hashes are in build_provenance.json. This directory does not claim that HEAD already contains those edits.', '', 'Full individual-GEMM ratios: gemmini_vs_lumixed_matmuls.csv. Projection-only ratios: gemmini_vs_lumixed.csv. Estimates use actual invocation/active cycles multiplied by 28/56/28/56/28, not a Python performance model. They exclude attention, normalization, RoPE, nonlinearities and the vocabulary head. Diagnostic cycle-capped traces are not benchmark failures or completed GEMMs.']
 if (OUT/'fp32_accumulation_verification.json').exists():
  exact=json.loads((OUT/'fp32_accumulation_verification.json').read_text())
  lines += ['', 'Additional exact FP32 accumulation verification:', '', f"**{exact['exact_matches']:,}/{exact['elements']:,} outputs bit-exact to Gemmini tiled FP32 arithmetic; {exact['mismatches']} mismatches.**", '', 'For these captured inputs, X is exactly an integer multiple of 2^-12 with |X|<=1. Products and within-DIM PE sums fit the FP32 significand exactly (8*4096*128 < 2^24). An independent integer reference forms each exact DIM-wide dot, then RNE-rounds every accumulator addition to 24 significant bits. No floating-point reduction is used in this reference. The result is additionally compared bit-for-bit with all hardware outputs. This explains differences from LUMIXED-style single-rounded exact sums without relaxing the original criterion. See fp32_accumulation_verification.csv and each case tiled_reference_verification.json.', '', '```sh', 'python3 verify_tiled_reference.py', '```']
 lines += ['', 'To execute a fresh replay rather than reuse existing verified results, choose a new empty destination (compiled simulators can still be reused):', '', '```sh', 'GEMMINI_EDITED_RESULTS_DIR=/tmp/gemmini-qwen-replay python3 run_benchmark.py start', 'GEMMINI_EDITED_RESULTS_DIR=/tmp/gemmini-qwen-replay python3 run_benchmark.py status', '```']
 (OUT/'README.md').write_text('\n'.join(lines)+'\n')

def worker():
 OUT.mkdir(parents=True,exist_ok=True);(HERE/'cache').mkdir(exist_ok=True)
 lock=(HERE/'cache/worker.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2]);os.nice(10)
 (HERE/'cache/worker.pid').write_text(str(os.getpid()));env=environment();ref=refmodule()
 # Build directly; no dependency on an earlier manually launched build.
 sim4=build('EditedGemmini4RocketConfig',env)
 run([sys.executable,HERE/'test_mac.py'],OUT/'mac_unit/runner.log',env)
 source={str(p):sha(p) for p in [*sorted((CY/'generators/gemmini/src/main/scala/gemmini').glob('*.scala')),CY/'generators/chipyard/src/main/scala/config/GemminiEditedConfigs.scala',HERE/'harness.c',HERE/'gemmini_edited.h']}
 if (OUT/'provenance.json').exists():
  prior=json.loads((OUT/'provenance.json').read_text())['source_sha256']
  if prior!=source:raise RuntimeError('Existing evidence belongs to different sources. Preserve this results directory and choose a separate results destination before rerunning.')
 if not (OUT/'provenance.json').exists():save(OUT/'provenance.json',dict(chipyard_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=CY,text=True).strip(),upstream_gemmini='8c3f9923a44a2fe2c7930587be297d6d4f8c09ca',source_sha256=source))
 shutil.copyfile(HERE/'acceptance.txt',OUT/'acceptance.txt')
 configs=[dict(array=f'{d}x{d}',GEMMINI_EDITED=True,FP_bits=32,weight_bits=8,output_bits=32,dataflow='WS',scratchpad_KiB=32,accumulator_KiB=4,dma_bits=64,dma_max_bytes=64,in_flight_requests_per_pool=16,num_counter=8,scaling=False) for d in [4,8]];csvout(OUT/'configurations.csv',configs)
 # Predeclared directed FP32-only input values distinguish FP32 from FP16.
 for name,k,n,directed in [('fp32_directed',1,4,True),('small_random',32,9,False),('partial_tail',33,7,False),('multi_k_chunk',257,65,False)]:
  if cached_execute(4,sim4,name,k,n,0,env,ref,directed)['result']!='PASS':raise RuntimeError('4x4 smoke failed')
 stock=build('StockGemminiFP32RocketConfig',env)
 if cached_execute(4,stock,'stock_gate',32,9,0,env,ref,stock=True)['result']!='PASS':raise RuntimeError('Stock Gemmini gate failed')
 sim8=build('EditedGemmini8RocketConfig',env)
 for name,k,n,directed in [('fp32_directed',1,4,True),('small_random',32,9,False),('partial_tail',33,7,False),('multi_k_chunk',257,65,False)]:
  if cached_execute(8,sim8,name,k,n,0,env,ref,directed)['result']!='PASS':raise RuntimeError('8x8 smoke failed')
 def full_case(dim,sim,name,k,n,count):
  if any(not Path(p).exists() or sha(p)!=h for p,h in source.items()):raise RuntimeError('Sources changed during batch')
  return cached_execute(dim,sim,name,k,n,count,env,ref)
 # Two isolated simulators share a two-core affinity mask; no concurrent builds.
 with ThreadPoolExecutor(max_workers=2) as pool:
  jobs=[pool.submit(full_case,dim,sim,name,k,n,count) for dim,sim in [(4,sim4),(8,sim8)] for name,k,n,count in SHAPES]
  for future in as_completed(jobs):future.result();summarize()
 status=json.loads((OUT/'status.json').read_text())
 if status['passed']==10:
  run([sys.executable,HERE/'verify_tiled_reference.py'],OUT/'tiled_reference_runner.log',env)
  exact=json.loads((OUT/'fp32_accumulation_verification.json').read_text())
  if exact['result']!='PASS':raise RuntimeError('Exact tiled FP32 reference mismatch; see fp32_accumulation_verification.json')
  summarize();save(OUT/'completed.json',json.loads((OUT/'status.json').read_text()))
 else:raise RuntimeError('Full cases contain failures')

if __name__=='__main__':
 action=sys.argv[1] if len(sys.argv)>1 else 'status'
 if action=='start':
  HERE.mkdir(exist_ok=True)
  with (HERE/'benchmark-console.log').open('ab') as f:
   p=subprocess.Popen([sys.executable,'-u',str(Path(__file__).resolve()),'worker'],cwd=HERE,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True);print('Started worker',p.pid)
 elif action=='worker':
  try:worker()
  except Exception as e:save(OUT/'worker_error.json',dict(error=str(e)));raise
 else:
  pidfile=HERE/'cache/worker.pid'
  print('Worker PID:',pidfile.read_text().strip() if pidfile.exists() else 'not started')
  print('Progress:',HERE/'benchmark-console.log')
  for name in ['status.json','worker_error.json']:
   if (OUT/name).exists():print((OUT/name).read_text())
