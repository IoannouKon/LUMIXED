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
work=ROOT/'cache/exact_scaled_scaled_generator';work.mkdir(parents=True,exist_ok=True)
scala=work/'PublicationExactScaled.scala'
scala.write_text('''package publicationcycles
import org.chipsalliance.cde.config.Config
class PublicationExactScaled extends Config(new Config((site,here,up) => {
 case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(ROUNDED_ACCUMULATION=false)
}) ++ new roundedaccuracy.RoundedB8RF4YS4ID8Scaled)
''')
classes=work/'classes';c.compile_scala([scala],classes,base)
jar=work/'generator.jar';shutil.copy2(base,jar)
with zipfile.ZipFile(jar,'a',compression=zipfile.ZIP_DEFLATED) as z:
 for f in classes.rglob('*.class'):z.write(f,str(f.relative_to(classes)))
# Exact counterpart; same generator/dependencies/capacities, only flag override.
simdir=ROOT/'build/exact_scaled/sim';simdir.mkdir(parents=True,exist_ok=True)
dram=OLD/'build/B8_RF4_YS4_unscaled/dramsim'
cmd=['make','-f',str(CY/'sims/verilator/Makefile'),'-j1',f'base_dir={CY}',f'sim_dir={simdir}','CONFIG=PublicationExactScaled','CONFIG_PACKAGE=publicationcycles',f'GENERATOR_CLASSPATH={jar}',f'TAPEOUT_CLASSPATH={c.TAPEOUT}',f'dramsim_dir={dram}',f'dramsim_lib={dram}/libdramsim.a','SBT=/bin/false','CHIPYARD_SCALA_SOURCES=','CHIPYARD_VLOG_SOURCES=','TAPEOUT_SCALA_SOURCES=','TAPEOUT_VLOG_SOURCES=','SCALA_BUILDTOOL_DEPS=','SBT_SOURCES=','NUMACTL=0','-o',str(c.TAPEOUT),'verilog']
c.run(cmd,simdir,ROOT/'cache/exact_scaled_generate.log')
generated=next((simdir/'generated-src').glob('*/gen-collateral'))
modules={}
for f in list(generated.glob('*.sv'))+list(generated.glob('*.v')):
 for name in re.findall(r'(?m)^module\s+(\w+)',f.read_text()):modules[name]=f
pending=['LUMIXEDExample'];used=set()
while pending:
 f=modules[pending.pop()]
 if f in used:continue
 used.add(f);pending+=list(set(re.findall(r'\b[A-Za-z_]\w*\b',f.read_text())).intersection(modules)-{n for n,p in modules.items() if p in used})
obj=ROOT/'build/exact_scaled/obj'
cmd=['verilator','--cc','--assert','-Wno-fatal','--top-module','LUMIXEDExample','--prefix','VAccuracy','--Mdir',str(obj),*map(str,sorted(used))]
c.run(cmd,ROOT,ROOT/'cache/exact_scaled_verilate.log')
c.run(['make','-f','VAccuracy.mk','-j1'],obj,ROOT/'cache/exact_scaled_compile.log')
exact=link(obj,ROOT/'cache/control_exact_scaled')
c.save(ROOT/'cache/scaled_exact_model.json',dict(exact=str(exact),base_generator_sha256=c.sha(base),exact_generator_sha256=c.sha(jar)))
print('EXACT AND ROUNDED MODELS READY',flush=True)
