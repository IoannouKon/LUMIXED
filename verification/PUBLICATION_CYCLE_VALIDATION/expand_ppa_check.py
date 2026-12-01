from pathlib import Path
import os,json,re,zipfile,ast
import common as c
ROOT=c.ROOT;OLD=Path(os.environ["ACCURACY_ROOT"]);CY=c.CY
origin=ROOT/'compare_ppa_rtl.py'
tree=ast.parse(origin.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='preprocess')
exec(compile(ast.Module(body=[node],type_ignores=[]),str(origin),'exec'))
base=ROOT/'cache/ppa_off_scaled_generator/generator.jar'
work=ROOT/'cache/ppa_off_expanded';work.mkdir(parents=True,exist_ok=True)
original=(ROOT/'cache/ppa_off_scaled_generator/PpaOffReference.scala').read_text()
sources=[]
for b,rf,ys in [(4,4,4),(8,8,2),(16,4,2)]:
 name=f'PpaOffB{b}RF{rf}YS{ys}'
 text=original.replace('PpaOffReference',name).replace('banks_per_row=8,table_capacity_factor=4,parallel_rows=4',f'banks_per_row={b},table_capacity_factor={rf},parallel_rows={ys}').replace('GROUP_SCALE_YS=4',f'GROUP_SCALE_YS={ys}')
 path=work/(name+'.scala');path.write_text(text);sources.append(path)
classes=work/'classes';c.compile_scala(sources,classes,base)
jar=work/'generator.jar';__import__('shutil').copy2(base,jar)
with zipfile.ZipFile(jar,'a',compression=zipfile.ZIP_DEFLATED) as z:
 for f in classes.rglob('*.class'):z.write(f,str(f.relative_to(classes)))
all_results=[]
existing=json.loads((ROOT/'ppa_off_rtl_comparison.json').read_text())
all_results.append(dict(B=8,RF=4,YS=4,modules=len(existing),matched=sum(r['equal_synthesis_text'] for r in existing),all_equal=all(r['equal_synthesis_text'] for r in existing)))
for b,rf,ys in [(4,4,4),(8,8,2),(16,4,2)]:
 name=f'PpaOffB{b}RF{rf}YS{ys}';sim=ROOT/f'build/{name}/sim';sim.mkdir(parents=True,exist_ok=True)
 dram=OLD/f'build/B{b}_RF{rf}_YS{ys}_unscaled/dramsim'
 cmd=['make','-f',str(CY/'sims/verilator/Makefile'),'-j1',f'base_dir={CY}',f'sim_dir={sim}',f'CONFIG={name}','CONFIG_PACKAGE=publicationcycles',f'GENERATOR_CLASSPATH={jar}',f'TAPEOUT_CLASSPATH={c.TAPEOUT}',f'dramsim_dir={dram}',f'dramsim_lib={dram}/libdramsim.a','SBT=/bin/false','CHIPYARD_SCALA_SOURCES=','CHIPYARD_VLOG_SOURCES=','TAPEOUT_SCALA_SOURCES=','TAPEOUT_VLOG_SOURCES=','SCALA_BUILDTOOL_DEPS=','SBT_SOURCES=','NUMACTL=0','-o',str(c.TAPEOUT),'verilog']
 c.run(cmd,sim,work/(name+'.log'))
 gen=next((sim/'generated-src').glob('*/gen-collateral'));cur=next((OLD/f'build/B{b}_RF{rf}_YS{ys}_unscaled/sim/generated-src').glob('*/gen-collateral'))
 results=[]
 for f in gen.glob('*.sv'):
  other=cur/f.name
  if other.exists():results.append(dict(module=f.name,equal_synthesis_text=preprocess(f.read_text())==preprocess(other.read_text()),reference_sha256=c.sha(f),current_sha256=c.sha(other)))
 c.save(ROOT/f'ppa_off_rtl_B{b}_RF{rf}_YS{ys}.json',results)
 all_results.append(dict(B=b,RF=rf,YS=ys,modules=len(results),matched=sum(r['equal_synthesis_text'] for r in results),all_equal=all(r['equal_synthesis_text'] for r in results)))
 print('PPA CONFIG',all_results[-1],flush=True)
c.save(ROOT/'ppa_off_all_geometries.json',all_results)
