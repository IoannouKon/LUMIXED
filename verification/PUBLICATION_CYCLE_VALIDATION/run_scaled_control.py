from pathlib import Path
import os,json,csv,struct
import common as c
from cycle_run import execute,savecsv
rows=list(csv.DictReader((c.ROOT/'exact_vs_rounded_cycles.csv').open()))
exact=json.loads((c.ROOT/'cache/scaled_exact_model.json').read_text())['exact']
rounded=c.ROOT/'cache/models/B8_RF4_YS4_scaled/simulator'
for bits in [8,4,2]:
 for k in [96,384]:
  ds=c.ROOT/f'raw/control_inputs/W{bits}_K{k}';expected=(ds/'expected.bin').read_bytes()
  for g in [32,64,128]:
   groupds=c.ROOT/f'raw/scaled_control_inputs/W{bits}_K{k}_G{g}';groupds.mkdir(parents=True,exist_ok=True)
   for name in ['input.bin','weights.bin','expected.bin']:(groupds/name).write_bytes((ds/name).read_bytes())
   (groupds/'scales.bin').write_bytes(struct.pack('<'+'H'*(((k+g-1)//g)*8),*([0x3c00]*(((k+g-1)//g)*8))))
   result={}
   for mode,exe in [('exact',exact),('rounded',rounded)]:
    folder=c.ROOT/f'raw/controlled_scaled/{mode}_W{bits}_K{k}_G{g}'
    res=execute(exe,groupds,4,k,8,bits,8,4,4,g,folder,wave=True)
    assert (folder/'output.bin').read_bytes()==expected
    result[mode]=res
   e,z=result['exact'],result['rounded']
   rows.append(dict(B=8,RF=4,YS=4,DMA_ID=8,R=4,K=k,N=8,W=bits,scaling='ON',group_size=g,k_windows=(k+32*(1<<(8-bits))-1)//(32*(1<<(8-bits))),**{f'exact_{s}':e[s] for s in e if s not in ['wall_seconds','output_sha256']},**{f'rounded_{s}':z[s] for s in z if s not in ['wall_seconds','output_sha256']},**{f'delta_{s}':z[s]-e[s] for s in ['load_x','generate_brams','load_w','select_accumulate','store_o','load_w_and_select','total']}))
   print('SCALED CONTROL',bits,k,g,rows[-1]['delta_total'],flush=True)
savecsv(c.ROOT/'exact_vs_rounded_cycles.csv',rows)
