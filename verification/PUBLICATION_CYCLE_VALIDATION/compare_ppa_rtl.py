from pathlib import Path
import os,json,hashlib,subprocess,zipfile,tarfile,sys,re,shutil
import common as c
CY=c.CY;ROOT=c.ROOT;OLD=Path(os.environ["ACCURACY_ROOT"])
def signal_header(obj,out):
 text=(obj/'VAccuracy___024root.h').read_text()
 pending='d.rootp->LUMIXEDExample__DOT__roundedPending' if 'LUMIXEDExample__DOT__roundedPending;' in text else '0'
 code='''#include <string>
static void sample_wave(FILE*f,uint64_t t,VAccuracy&d){
 auto bits=[](unsigned v,unsigned n){std::string s;for(int i=n-1;i>=0;--i)s+=((v>>i)&1)?'1':'0';return s;};
 std::fprintf(f,"#%llu\\nb%s !\\nb%u %c\\nb%u #\\nb%s $\\n",(unsigned long long)(t*10),
 bits(d.rootp->LUMIXEDExample__DOT__state,3).c_str(),unsigned(PENDING),34,
 unsigned(d.rootp->LUMIXEDExample__DOT__selectionValid_3),bits(d.rootp->LUMIXEDExample__DOT__i_w_start,16).c_str());}
'''.replace('PENDING',pending)
 out.mkdir(parents=True,exist_ok=True);(out/'model_signals.h').write_text(code)
def link(obj,out):
 signal_header(obj,out)
 inc=CY/'.conda-env/share/verilator/include'
 cmd=['g++','-O2','-std=c++17','-pthread',f'-I{obj}',f'-I{inc}',f'-I{inc}/vltstd',f'-I{out}',str(ROOT/'cycle_driver.cpp'),str(ROOT/'dpi_stub.cpp'),str(obj/'VAccuracy__ALL.a')]+[str(obj/x) for x in ['verilated.o','verilated_threads.o','verilated_dpi.o'] if (obj/x).exists()]+['-latomic','-o',str(out/'simulator')]
 c.run(cmd,out,out/'link.log');return out/'simulator'
# Compile just the exact override against the original generator classes.
base=next((OLD/'build').glob('classpath*/generator.jar'))
work=ROOT/'cache/ppa_off_scaled_generator';work.mkdir(parents=True,exist_ok=True)

oldsrc=ROOT/'cache/ppa_off_sources';oldsrc.mkdir(parents=True,exist_ok=True)
revision='c1d7d78e43f8d46fd08f0ad29afcbe26eb1ca2f9'
paths=subprocess.check_output(['git','ls-tree','-r','--name-only',revision,'--','generators/LUMIXED/src/main/scala'],cwd=CY,text=True).splitlines()
for name in paths:
 if name.endswith('.scala'):(oldsrc/Path(name).name).write_bytes(subprocess.check_output(['git','show',f'{revision}:{name}'],cwd=CY))
scala=work/'PpaOffReference.scala'
scala.write_text('''package publicationcycles
import org.chipsalliance.cde.config.Config
class PpaOffReference extends Config(new Config((site,here,up) => {
 case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
 Rin=4,Cin=3072,Cout=3072,banks_per_row=8,table_capacity_factor=4,parallel_rows=4,
 FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,minInputBits=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
 Dma_Ids=8,DMA_Bytes=8,W_BUFFS=2,BRAM_OUTPUTS=true,ROUNDED_ACCUMULATION=true,
 GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=false,GROUP_SCALE_YS=4,DEBUG=true,
 EARLY_WEIGHT_BUFFER_RELEASE=false,WEIGHT_DMA_BURSTS=false,SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false)
}) ++ new chipyard.LUMIXEDRocketConfig)
''')
classes=work/'classes';c.compile_scala(list(oldsrc.glob('*.scala'))+[scala],classes)
jar=work/'generator.jar';c.overlay_jar(classes,jar)
# Exact counterpart; same generator/dependencies/capacities, only flag override.
simdir=ROOT/'build/ppa_off/sim';simdir.mkdir(parents=True,exist_ok=True)
dram=OLD/'build/B8_RF4_YS4_unscaled/dramsim'
cmd=['make','-f',str(CY/'sims/verilator/Makefile'),'-j1',f'base_dir={CY}',f'sim_dir={simdir}','CONFIG=PpaOffReference','CONFIG_PACKAGE=publicationcycles',f'GENERATOR_CLASSPATH={jar}',f'TAPEOUT_CLASSPATH={c.TAPEOUT}',f'dramsim_dir={dram}',f'dramsim_lib={dram}/libdramsim.a','SBT=/bin/false','CHIPYARD_SCALA_SOURCES=','CHIPYARD_VLOG_SOURCES=','TAPEOUT_SCALA_SOURCES=','TAPEOUT_VLOG_SOURCES=','SCALA_BUILDTOOL_DEPS=','SBT_SOURCES=','NUMACTL=0','-o',str(c.TAPEOUT),'verilog']
c.run(cmd,simdir,ROOT/'cache/ppa_off_generate.log')
generated=next((simdir/'generated-src').glob('*/gen-collateral'))
modules={}
for f in list(generated.glob('*.sv'))+list(generated.glob('*.v')):
 for name in re.findall(r'(?m)^module\s+(\w+)',f.read_text()):modules[name]=f
pending=['LUMIXEDExample'];used=set()
while pending:
 f=modules[pending.pop()]
 if f in used:continue
 used.add(f);pending+=list(set(re.findall(r'\b[A-Za-z_]\w*\b',f.read_text())).intersection(modules)-{n for n,p in modules.items() if p in used})
obj=ROOT/'build/ppa_off/obj'
cmd=['verilator','--cc','--assert','-Wno-fatal','--top-module','LUMIXEDExample','--prefix','VAccuracy','--Mdir',str(obj),*map(str,sorted(used))]
c.run(cmd,ROOT,ROOT/'cache/ppa_off_verilate.log')

# Generated RTL comparison only: no synthesis or model compilation.
reference=generated
current=next((OLD/'build/B8_RF4_YS4_unscaled/sim/generated-src').glob('*/gen-collateral'))
def preprocess(text):
 lines=[];stack=[];active=True
 for line in text.splitlines():
  m=re.match(r'\s*\x60(ifdef|ifndef|else|endif)\b\s*(\w+)?',line)
  if m:
   kind,name=m.groups()
   if kind in ['ifdef','ifndef']:
    cond=(name=='SYNTHESIS');cond=cond if kind=='ifdef' else not cond
    stack.append((active,cond));active=active and cond
   elif kind=='else':
    parent,cond=stack[-1];stack[-1]=(parent,not cond);active=parent and not cond
   else:parent,cond=stack.pop();active=parent
   continue
  if active:lines.append(line)
 clean='\n'.join(lines)
 clean=re.sub(r'/\*.*?\*/','',clean,flags=re.S);clean=re.sub(r'//[^\n]*','',clean)
 return re.sub(r'\s+','',clean)
comparison=[]
for f in sorted(reference.glob('*.sv')):
 other=current/f.name
 if not other.exists():continue
 a,b=preprocess(f.read_text()),preprocess(other.read_text())
 comparison.append(dict(module=f.name,equal_synthesis_text=a==b,reference_sha256=c.sha(f),current_sha256=c.sha(other)))
c.save(ROOT/'ppa_off_rtl_comparison.json',comparison)
print('PPA OFF NORMALIZED RTL MATCH',sum(r['equal_synthesis_text'] for r in comparison),len(comparison),flush=True)
