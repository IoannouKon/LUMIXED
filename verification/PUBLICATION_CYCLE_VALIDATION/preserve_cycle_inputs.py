#!/usr/bin/env python3
"""Preserve original firmware/reference bytes outside Git for exact cycle replay."""
from pathlib import Path
import os,json,shutil
import common as c
ROOT=c.ROOT;OLD=Path(os.environ['ACCURACY_ROOT'])
def preserve():
 from rocket_sweep import allrows
 records=[]
 for row in allrows():
  mode='scaled' if row['scaling']=='ON' else 'unscaled'
  case=f"B{row['B']}_RF{row['RF']}_YS{row['YS']}_ID8_{mode}_W{row['W']}_{row['projection']}"
  src=OLD/'runs/main'/case
  record=dict(case=case,files={},input_sha256=row['input_sha256'],weights_sha256=row['weights_sha256'],scales_sha256=row['scales_sha256'])
  for name,expected in [('test.riscv',row['elf_sha256']),('expected.bin',row['reference_sha256'])]:
   original=src/name;assert c.sha(original)==expected
   dest=ROOT/'raw/firmware'/f'{expected}{original.suffix}';dest.parent.mkdir(parents=True,exist_ok=True)
   if not dest.exists():shutil.copy2(original,dest)
   assert c.sha(dest)==expected
   record['files'][name]=dict(path=str(dest.relative_to(ROOT)),sha256=expected,bytes=dest.stat().st_size)
  record['compile_command']=json.loads((src/'compile.command.json').read_text())
  record['configuration']=json.loads((src/'configuration.json').read_text())
  records.append(record)
 text=json.dumps(records,indent=2)+'\n'
 for a,b in [(str(OLD),'$ACCURACY_ROOT'),(str(ROOT),'$CYCLE_ROOT'),(str(c.CY),'$CHIPYARD_ROOT')]:text=text.replace(a,b)
 (ROOT/'firmware_evidence_manifest.json').write_text(text)
 print('Preserved firmware and exact references for',len(records),'cases, separately from Git',flush=True)
if __name__=='__main__':preserve()
