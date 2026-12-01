#!/usr/bin/env python3
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import common as c
D=c.ROOT/"stress_root_cause"
def main():
 old=json.loads((c.ROOT/"artifact_manifest.json").read_text())
 changed=[v["path"] for v in old["files"] if not (c.ROOT/v["path"]).exists() or c.sha(c.ROOT/v["path"])!=v["sha256"]]
 assert not changed,changed
 sources=json.loads((c.ROOT/"production_sources.json").read_text())
 assert all(c.sha(c.CY/path)==expected for path,expected in sources.items())
 root_rows=[]
 for path in (c.ROOT/"runs/stress_root_cause").glob("*/result.json"):
  v=json.loads(path.read_text());assert v["result"]=="COMPLETE" and v["simulator_exit"]==0
  assert all(v["arithmetic"][k]==0 for k in ["arithmetic_bit_mismatches","uninitialized_output_updates","missing_output_states","final_retirement_output_mismatches"])
  assert c.sha(path.parent/"output.bin")==v["output_sha256"]
  assert json.loads((path.parent/"partial_reference_check.json").read_text())["delta_scale_multiset_match"]
  root_rows.append(str(path.parent.relative_to(c.ROOT)))
 assert len(root_rows)==6
 result=dict(prior_manifest_files_checked=len(old["files"]),prior_evidence_unchanged=True,production_sources_unchanged=True,new_focused_Verilator_cases=root_rows,original_manifest_sha256=c.sha(c.ROOT/"artifact_manifest.json"))
 c.save(D/"audit.json",result)
 paths=[c.ROOT/"STRESS_TEST_ROOT_CAUSE.md"]+list(D.rglob("*"))+list((c.ROOT/"runs/stress_root_cause").rglob("*"))
 files=[]
 for path in sorted(set(paths)):
  if path.is_file() and "__pycache__" not in path.parts and path.name!="manifest.json":
   files.append(dict(path=str(path.relative_to(c.ROOT)),bytes=path.stat().st_size,sha256=c.sha(path)))
 c.save(D/"manifest.json",dict(files=files,files_count=len(files),**result))
 print(json.dumps(result,indent=2))
if __name__=="__main__":main()
