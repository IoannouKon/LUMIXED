#!/usr/bin/env python3
import json,tarfile,itertools
from pathlib import Path
import common as c
def main():
 sources=json.loads((c.ROOT/"production_sources.json").read_text())
 assert all(c.sha(c.CY/path)==expected for path,expected in sources.items()),"Production RTL modified"
 expected=set(itertools.product([(4,4,4),(8,4,4),(8,8,2),(16,4,2)],["scaled","unscaled"],[8,4,2],["Q","K_V","O","GATE_UP","DOWN"]))
 observed=set();failures=[];checked=0
 for p in sorted((c.ROOT/"runs").glob("*/*/result.json")):
  row=json.loads(p.read_text());folder=p.parent;meta=row["metadata"]
  if row["suite"]=="main":observed.add(((row["B"],row["RF"],row["YS"]),row["mode"],row["precision"],row["case"]))
  if row.get("result")!="COMPLETE":failures.append(str(folder.relative_to(c.ROOT)));continue
  for file,key in [("input.bin","input_sha256"),("weights.bin","weights_sha256"),("expected.bin","expected_sha256")]+([("scales.bin","scales_sha256")] if row["mode"]=="scaled" else []):
   assert c.sha(folder/file)==meta[key],(folder,key)
  assert c.sha(folder/"output.bin")==row["output_sha256"]
  assert (folder/"output.bin").stat().st_size==meta["R"]*meta["N"]*4
  assert c.sha(folder/"retirement.bin.gz")==row["retirement_trace_sha256"]
  assert row["simulator_exit"]==0
  if row["suite"]=="main":
   with tarfile.open(c.CY/meta["reference_archive"]) as archive:
    original=json.load(archive.extractfile(meta["reference_member"].replace("expected.bin","result.json")))
   cfg=f"B{row['B']}_RF{row['RF']}_YS{row['YS']}_ID8_R4"
   assert original["design"]==cfg and original["mode"]==row["mode"]
   for key in ["input_sha256","weights_sha256","expected_sha256"]+(["scales_sha256"] if row["mode"]=="scaled" else []):assert original[key]==meta[key]
   c.save(folder/"archived_exact_provenance.json",original)
  checked+=1
 missing=expected-observed;extra=observed-expected
 result=dict(production_sources_unchanged=True,payload_hashes_checked_cases=checked,main_configurations_observed=len(observed),
  missing_main_configurations=[str(x) for x in sorted(missing)],extra_main_configurations=[str(x) for x in sorted(extra)],
  failed_cases=failures,main_coverage_complete=not missing and not extra)
 c.save(c.ROOT/"audit.json",result);print(json.dumps(result,indent=2),flush=True)
if __name__=="__main__":main()
