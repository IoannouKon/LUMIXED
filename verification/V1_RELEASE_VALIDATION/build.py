from common import *
import re
MODES=['OffExact','OffRounded','OnExact','OnRounded']
def jars():
 d={}
 for version,src in [('original',C/'original/SignExtractor.scala'),('release',L/'src/main/scala/SignExtractor.scala')]:
  folder=C/version;folder.mkdir(exist_ok=True);target=folder/'generator.jar';key=dict(sign_extractor=sha(src),config=sha(E/'ReleaseConfigs.scala'),base=sha(C/'toolchain/publication-generator.jar'))
  if not (folder/'complete.json').exists() or json.loads((folder/'complete.json').read_text())['key']!=key:
   compiler([src,E/'ReleaseConfigs.scala'],folder/'classes');overlay(folder/'classes',target);save(folder/'complete.json',dict(key=key,sha256=sha(target)))
  d[version]=target
 return d

def probe(j):
 results=[]
 for version in ['original','release']:
  d=R/'raw'/f'probe_{version}';d.mkdir(parents=True,exist_ok=True)
  rc=run([T/'bin/java','-cp',j[version],'releasevalidation.EmitSignExtractor','16','2',d/'rtl'],d/'elaboration.log',expected=None)
  text=(d/'elaboration.log').read_text();assert rc!=0
  required='not fully initialized' if version=='original' else 'Unsupported activation configuration: XBitWidth=16 with MIN_INT_BITS=2'
  if version=='original':assert ('io.out' in text or 'io_out' in text) and ('not fully initialized' in text or 'not fully driven' in text or 'not driven' in text),text[-1500:]
  else:assert required in text and 'not fully initialized' not in text,text[-1500:]
  save(d/'result.json',dict(result='PASS',purpose='reproduce original undriven output' if version=='original' else 'explicit unsupported activation rejection',returncode=rc,log_sha256=sha(d/'elaboration.log')));results.append(json.loads((d/'result.json').read_text()))
 for width in [16,32]:
  generated={}
  for version in ['original','release']:
   d=R/'raw'/f'probe_supported_{width}_{version}';d.mkdir(parents=True,exist_ok=True)
   run([T/'bin/java','-cp',j[version],'releasevalidation.EmitSignExtractor',width,8,d/'rtl'],d/'elaboration.log')
   generated[version]=d/'rtl/ChunkSignExtender.sv'
  same=normalized(generated['original'].read_text())==normalized(generated['release'].read_text());assert same
  results.append(dict(result='PASS',purpose=f'supported XBitWidth={width}, MIN_INT_BITS=8 unchanged',returncode=0,normalized_rtl_identical=True))
 save(E/'sign_extractor_check.json',results)

def generate(jar,mode,version):
 folder=C/'rtl'/version/mode;folder.mkdir(parents=True,exist_ok=True)
 if (folder/'complete.json').exists() and json.loads((folder/'complete.json').read_text())['jar']==sha(jar):return next(folder.glob('generated-src/*/gen-collateral'))
 args=[T/'bin/make','-f',CY/'sims/verilator/Makefile','-j2',f'base_dir={CY}',f'sim_dir={folder}',f'CONFIG={mode}','CONFIG_PACKAGE=releasevalidation',f'GENERATOR_CLASSPATH={jar}',f'TAPEOUT_CLASSPATH={C}/toolchain/tapeout.jar','SBT=/bin/false','CHIPYARD_SCALA_SOURCES=','CHIPYARD_VLOG_SOURCES=','TAPEOUT_SCALA_SOURCES=','TAPEOUT_VLOG_SOURCES=','SCALA_BUILDTOOL_DEPS=','SBT_SOURCES=','NUMACTL=0','-o',C/'toolchain/tapeout.jar','verilog']
 run(args,folder/'elaborate.log',cwd=folder);gen=next(folder.glob('generated-src/*/gen-collateral'));save(folder/'complete.json',dict(jar=sha(jar),top_sha256=sha(gen/'LUMIXEDExample.sv')));return gen

def closure(gen):
 m={}
 for p in [*gen.glob('*.sv'),*gen.glob('*.v')]:
  for block in re.finditer(r'(?ms)^\s*module\s+(\w+)\b.*?^\s*endmodule\b[^\n]*',p.read_text(errors='replace')):m[block[1]]=(p,block[0])
 used=set();todo=['LUMIXEDExample']
 while todo:
  n=todo.pop()
  if n in used:continue
  used.add(n);tokens=set(re.findall(r'\b[A-Za-z_]\w*\b',re.sub(r'/\*.*?\*/|//[^\n]*','',m[n][1],flags=re.S)));todo.extend((tokens&set(m))-used)
 return m,used

def normalized(t):
 t=re.sub(r'/\*.*?\*/|//[^\n]*','',t,flags=re.S)
 t=re.sub(r'(?:[\w./-]+/)?[\w.-]+\.scala:\d+(?::\d+)?','SOURCE.scala:LINE',t)
 return re.sub(r'\s+','',t)
def compare(a,b):
 ma,ua=closure(a);mb,ub=closure(b)
 bad=[n for n in sorted(ua|ub) if n not in ma or n not in mb or normalized(ma[n][1])!=normalized(mb[n][1])]
 return dict(result='PASS' if not bad else 'FAIL',original_modules=len(ua),release_modules=len(ub),different_modules=bad,method='full reachable module bodies including SRAM; comments/diagnostic source locations/whitespace only normalized')
def observer(mode):
 if 'Rounded'not in mode:return None
 lines=['module ReleaseObserver(input clock,reset,input[31:0] rowGroup,column,input first,input[31:0]scale']
 for y in range(4):lines.append(f',input valid{y},input[31:0] delta{y},actual{y}')
 lines+=[');','import "DPI-C" function void rounded_accuracy_retire(input int unsigned row,column,first,delta,scale,actual,cycle);','int unsigned cycle=0,col,base;bit init;logic[31:0]sc;']
 for y in range(4):lines.append(f'bit v{y};logic[31:0]d{y};')
 lines+=['always @(posedge clock) begin cycle<=cycle+1;col<=column;base<=rowGroup*4;init<=first;sc<=scale;']
 for y in range(4):lines.append(f'v{y}<=!reset&&valid{y};d{y}<=delta{y};')
 lines+=['end','always @(negedge clock) begin']
 for y in range(4):lines.append(f'if(v{y})rounded_accuracy_retire(base+{y},col,init,d{y},sc,actual{y},cycle);')
 lines+=['end','endmodule']
 ports=['.clock(clock)','.reset(reset)','.rowGroup(loops_cnt[31:0])',".column(32'(outputMemory.io_updateColumn))",'.first(outputMemory.io_first)', '.scale(outputMemory.io_scale)' if mode.startswith('On') else ".scale(32'h3f800000)"]
 for y in range(4):ports += [f'.valid{y}(outputMemory.io_updateValid_{y})',f'.delta{y}(outputMemory.io_delta_{y})',f'.actual{y}(outputMemory.previousWords_{y}[31:0])']
 lines+=['bind LUMIXEDExample ReleaseObserver release_observer('+','.join(ports)+');'];p=C/'observer'/f'{mode}.sv';p.parent.mkdir(exist_ok=True);p.write_text('\n'.join(lines)+'\n');return p

def build(gen,mode):
 folder=C/'sim'/mode;folder.mkdir(parents=True,exist_ok=True);exe=folder/'obj/VRelease';m,used=closure(gen);files=sorted({m[n][0] for n in used});obs=observer(mode)
 key=dict(sources={str(p):sha(p) for p in files},driver=sha(E/'driver.cpp'),retire=sha(E/'retirement.cpp'),observer=sha(obs) if obs else None)
 if (folder/'complete.json').exists() and exe.exists() and json.loads((folder/'complete.json').read_text())['key']==key:return exe
 run([T/'bin/verilator','--cc','--exe','--build','--timing','--assert','-Wno-fatal','--top-module','LUMIXEDExample','--prefix','VRelease','--Mdir',folder/'obj','-j','2','-CFLAGS','-O2 -std=c++17',*files,*([obs] if obs else []),E/'driver.cpp',E/'retirement.cpp'],folder/'build.log',timeout=3600)
 save(folder/'complete.json',dict(key=key,sha256=sha(exe)));return exe
