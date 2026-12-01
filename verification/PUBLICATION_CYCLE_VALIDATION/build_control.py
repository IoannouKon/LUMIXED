from pathlib import Path
import os,json,hashlib,subprocess,zipfile,tarfile,sys,re,shutil
CY=Path(os.environ['CHIPYARD_ROOT'])
OLD=Path(os.environ['ACCURACY_ROOT'])
LMX=Path(__file__).resolve().parents[2]
ROOT=LMX/'verification/PUBLICATION_CYCLE_VALIDATION';ROOT.mkdir(parents=True,exist_ok=True)
os.environ['CHIPYARD_ROOT']=str(CY);os.environ['ACCURACY_ROOT']=str(OLD)
sys.path.insert(0,str(ROOT))
common=(OLD/'common.py').read_text().replace('CY=ROOT.parents[3]','CY=Path(os.environ["CHIPYARD_ROOT"])').replace('LMX=CY/"generators/LUMIXED"','LMX=ROOT.parents[1]').replace('str(ROOT.parent/"MIXED_WIDTH_V1/cache/firtool-1.75.0/bin/firtool")','str(CY/"generators/LUMIXED/verification/MIXED_WIDTH_V1/cache/firtool-1.75.0/bin/firtool")')
(ROOT/'common.py').write_text(common)
import common as c
(ROOT/'.gitignore').write_text('cache/\nbuild/\nraw/\n__pycache__/\n')
sources={p.name:c.sha(p) for p in (LMX/'src/main/scala').glob('*.scala')}
old={Path(k).name:v for k,v in json.loads((OLD/'production_sources.json').read_text()).items()}
c.save(ROOT/'source_comparison.json',dict(standalone_revision='13c701bce0dc2e45fd0dba9877b65ab35b2beae8',current=sources,accuracy_snapshot=old,matching={k:sources.get(k)==v for k,v in old.items()}))
print('SOURCE MATCHES',sum(sources.get(k)==v for k,v in old.items()),len(old),flush=True)
# Counter/waveform driver: observe original hardware counters without changing RTL.
driver=(OLD/'accelerator_driver.cpp').read_text().replace('#include "verilated.h"','#include "verilated.h"\n#include "VAccuracy___024root.h"\n#include "model_signals.h"')
driver=driver.replace('VAccuracy dut(&context);','VAccuracy dut(&context);\n FILE *wave=nullptr; if(const char *p=std::getenv("CYCLE_VCD"))wave=std::fopen(p,"wb");\n if(wave)std::fprintf(wave,"$timescale 1ns $end\\n$scope module controller $end\\n$var wire 3 ! state $end\\n$var wire 1 %c pending $end\\n$var wire 1 # selection_valid $end\\n$var wire 16 $ k_window $end\\n$upscope $end\\n$enddefinitions $end\\n",34);')
driver=driver.replace('dut.clock=1;context.timeInc(5);dut.eval();','if(wave)sample_wave(wave,cycle,dut);\n  dut.clock=1;context.timeInc(5);dut.eval();')
driver=driver.replace('std::printf("DIRECT_TL ordered_latency=6 cycles=%llu stores=%u\\\\n"', 'std::printf("DIRECT_TL ordered_latency=6 cycles=%llu stores=%u\\\\n"') # unchanged
needle='  std::printf("BENCH_GUARDS'
idx=driver.index(needle)
driver=driver[:idx]+'''  auto *root=dut.rootp;
  std::printf("BENCH_CYCLES load_x=%llu generate_brams=%llu load_w=%llu select_accumulate=%llu store_o=%llu load_w_and_select=%llu total=%llu\\n",
   (unsigned long long)root->LUMIXEDExample__DOT__PC_loadX,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_Generate,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_loadW,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_Select,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_storeO,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_loadW_and_Select,
   (unsigned long long)(root->LUMIXEDExample__DOT__PC_loadX+root->LUMIXEDExample__DOT__PC_Generate+root->LUMIXEDExample__DOT__PC_loadW_and_Select+root->LUMIXEDExample__DOT__PC_storeO));
''' + driver[idx:]
(ROOT/'cycle_driver.cpp').write_text(driver)
# Reuse compiled RTL models only after preserving their source/configuration hashes.
(ROOT/'dpi_stub.cpp').write_text('extern "C" void rounded_accuracy_retire(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned) {}\n')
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
work=ROOT/'cache/exact_generator';work.mkdir(parents=True,exist_ok=True)
scala=work/'PublicationExact.scala'
scala.write_text('''package publicationcycles
import org.chipsalliance.cde.config.Config
class PublicationExact extends Config(new Config((site,here,up) => {
 case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(ROUNDED_ACCUMULATION=false)
}) ++ new roundedaccuracy.RoundedB8RF4YS4ID8Unscaled)
''')
classes=work/'classes';c.compile_scala([scala],classes,base)
jar=work/'generator.jar';shutil.copy2(base,jar)
with zipfile.ZipFile(jar,'a',compression=zipfile.ZIP_DEFLATED) as z:
 for f in classes.rglob('*.class'):z.write(f,str(f.relative_to(classes)))
# Re-link the matched rounded model, preserving original objects and executable.
rounded_obj=OLD/'build/B8_RF4_YS4_unscaled/direct/obj'
rounded=link(rounded_obj,ROOT/'cache/control_rounded')
print('ROUNDED LINKED',rounded,flush=True)
# Exact counterpart; same generator/dependencies/capacities, only flag override.
simdir=ROOT/'build/exact/sim';simdir.mkdir(parents=True,exist_ok=True)
dram=OLD/'build/B8_RF4_YS4_unscaled/dramsim'
cmd=['make','-f',str(CY/'sims/verilator/Makefile'),'-j1',f'base_dir={CY}',f'sim_dir={simdir}','CONFIG=PublicationExact','CONFIG_PACKAGE=publicationcycles',f'GENERATOR_CLASSPATH={jar}',f'TAPEOUT_CLASSPATH={c.TAPEOUT}',f'dramsim_dir={dram}',f'dramsim_lib={dram}/libdramsim.a','SBT=/bin/false','CHIPYARD_SCALA_SOURCES=','CHIPYARD_VLOG_SOURCES=','TAPEOUT_SCALA_SOURCES=','TAPEOUT_VLOG_SOURCES=','SCALA_BUILDTOOL_DEPS=','SBT_SOURCES=','NUMACTL=0','-o',str(c.TAPEOUT),'verilog']
c.run(cmd,simdir,ROOT/'cache/exact_generate.log')
generated=next((simdir/'generated-src').glob('*/gen-collateral'))
modules={}
for f in list(generated.glob('*.sv'))+list(generated.glob('*.v')):
 for name in re.findall(r'(?m)^module\s+(\w+)',f.read_text()):modules[name]=f
pending=['LUMIXEDExample'];used=set()
while pending:
 f=modules[pending.pop()]
 if f in used:continue
 used.add(f);pending+=list(set(re.findall(r'\b[A-Za-z_]\w*\b',f.read_text())).intersection(modules)-{n for n,p in modules.items() if p in used})
obj=ROOT/'build/exact/obj'
cmd=['verilator','--cc','--assert','-Wno-fatal','--top-module','LUMIXEDExample','--prefix','VAccuracy','--Mdir',str(obj),*map(str,sorted(used))]
c.run(cmd,ROOT,ROOT/'cache/exact_verilate.log')
c.run(['make','-f','VAccuracy.mk','-j1'],obj,ROOT/'cache/exact_compile.log')
exact=link(obj,ROOT/'cache/control_exact')
c.save(ROOT/'cache/models.json',dict(exact=str(exact),rounded=str(rounded),base_generator_sha256=c.sha(base),exact_generator_sha256=c.sha(jar),source=sources,accuracy_source=old))
print('EXACT AND ROUNDED MODELS READY',flush=True)
