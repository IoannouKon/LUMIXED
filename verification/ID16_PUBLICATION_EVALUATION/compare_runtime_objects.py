#!/usr/bin/env python3
"""Compare ELF code/data sections, allowing only known private-build path strings."""
import os,struct,json,hashlib
from pathlib import Path
import common as c
ROOT=c.ROOT;BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
def sections(path):
 data=path.read_bytes();assert data[:6]==b'\x7fELF\x02\x01'
 off=struct.unpack_from('<Q',data,40)[0];size,n,index=struct.unpack_from('<HHH',data,58)
 headers=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(n)]
 st=headers[index];names=data[st[4]:st[4]+st[5]]
 result={}
 for h in headers:
  name=names[h[0]:].split(b'\0',1)[0].decode()
  if h[2]&2 and h[1]!=8:result[name]=data[h[4]:h[4]+h[5]]
 return result
def main():
 output=[]
 for b,rf,ys in [(8,4,4),(8,8,2)]:
  for mode in ['unscaled','scaled']:
   name=f'B{b}_RF{rf}_YS{ys}_{mode}'
   old=next(p for p in [OLD/'build'/name,BASE/'build'/name] if (p/'sim'/f'simulator-chipyard.harness-RoundedB{b}RF{rf}YS{ys}ID8{mode.title()}').exists())
   new=ROOT/'build'/name
   old_collateral=next((old/'sim/generated-src').glob('*/gen-collateral'))
   new_collateral=next((new/'sim/generated-src').glob('*/gen-collateral'))
   for filename in ['mm.o','mm_dramsim2.o','SimDRAM.o']:
    a=next((old/'sim').rglob(filename));z=next((new/'sim').rglob(filename))
    sa=sections(a);sz=sections(z);assert sa.keys()==sz.keys()
    detail=[]
    for section in sa:
     x=sa[section];y=sz[section]
     # Same memory-manager code, copied under different private build roots.
     nx=x.replace(str(old_collateral).encode(),b'$GEN_COLLATERAL').replace(str(old).encode(),b'$BUILD_ROOT')
     ny=y.replace(str(new_collateral).encode(),b'$GEN_COLLATERAL').replace(str(new).encode(),b'$BUILD_ROOT')
     match=nx==ny
     detail.append(dict(section=section,bytes_id8=len(x),bytes_id16=len(y),identical=x==y,identical_after_build_path_normalization=match,
      id8_sha256=hashlib.sha256(x).hexdigest(),id16_sha256=hashlib.sha256(y).hexdigest()))
    bad=[d['section'] for d in detail if not d['identical_after_build_path_normalization']]
    output.append(dict(configuration=name,object=filename,id8_sha256=c.sha(a),id16_sha256=c.sha(z),sections=detail,unexplained_sections=bad,
     all_instruction_sections_identical=all(d['identical'] for d in detail if d['section'].startswith('.text'))))
 assert all(not r['unexplained_sections'] and r['all_instruction_sections_identical'] for r in output)
 sources=[]
 for r in output:
  for v in r['sections']:
   if v['section']=='.rodata.str1.1':v['difference_explanation']='Only embedded gen-collateral/build-path strings; normalized bytes identical'
 c.save(ROOT/'memory_runtime_section_comparison.json',output)
 print(json.dumps([dict(configuration=r['configuration'],object=r['object'],instruction_sections_identical=r['all_instruction_sections_identical'],unexplained=r['unexplained_sections']) for r in output],indent=2))
if __name__=='__main__':main()
