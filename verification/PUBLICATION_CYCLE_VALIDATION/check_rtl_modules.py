from pathlib import Path
import os,json,re,ast
import common as c
ROOT=c.ROOT;OLD=Path(os.environ['ACCURACY_ROOT'])
node=next(x for x in ast.parse((ROOT/'compare_ppa_rtl.py').read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='preprocess')
exec(compile(ast.Module(body=[node],type_ignores=[]),'preprocess','exec'))
def modules(folder):
 result={}
 for p in list(folder.glob('*.sv'))+list(folder.glob('*.v')):
  canon=preprocess(p.read_text())
  for part in canon.split('endmodule'):
   m=re.search(r'module([A-Za-z_$][A-Za-z0-9_$]*?)(?:#?\()',part)
   if m:result[m[1]]=part[m.start():]+'endmodule'
 return result
rows=[]
for b,rf,ys in [(4,4,4),(8,4,4),(8,8,2),(16,4,2)]:
 refdir=ROOT/f'build/PpaOffB{b}RF{rf}YS{ys}/sim' if (b,rf,ys)!=(8,4,4) else ROOT/'build/ppa_off/sim'
 ref=next((refdir/'generated-src').glob('*/gen-collateral'))
 cur=next((OLD/f'build/B{b}_RF{rf}_YS{ys}_unscaled/sim/generated-src').glob('*/gen-collateral'))
 a,z=modules(ref),modules(cur)
 diffs=[name for name in sorted(a.keys()&z.keys()) if a[name]!=z[name]]
 row=dict(B=b,RF=rf,YS=ys,reference_modules=len(a),current_modules=len(z),matched_modules=sum(a[name]==z[name] for name in a.keys()&z.keys()),different=diffs,reference_only=sorted(a.keys()-z.keys()),current_only=sorted(z.keys()-a.keys()),accelerator_top_identical=a['LUMIXEDExample']==z['LUMIXEDExample'])
 rows.append(row);print('MODULE MAP',row,flush=True)
c.save(ROOT/'ppa_off_module_map_comparison.json',rows)
