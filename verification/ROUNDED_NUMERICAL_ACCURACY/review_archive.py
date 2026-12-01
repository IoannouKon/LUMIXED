#!/usr/bin/env python3
"""Read-only numerical/table review; optional plot reproduction writes only cache/."""
import argparse,csv,json,math,collections
from pathlib import Path
import common as c
from metrics import metrics,np
import analyze
def loadcsv(path):return list(csv.DictReader(path.open()))
def compare(got,expected,context):
 for key,value in got.items():
  if key not in expected:continue
  text=expected[key]
  if value is None:assert text=="",(context,key,value,text)
  elif isinstance(value,(int,float)):
   assert text!="" and math.isclose(float(text),float(value),rel_tol=1e-12,abs_tol=1e-300),(context,key,value,text)
  else:assert str(value)==str(text),(context,key,value,text)
def identity(v):return tuple(str(v[k]) for k in ["suite","case","B","RF","YS","DMA_ID","mode","precision"])
def main():
 parser=argparse.ArgumentParser();parser.add_argument("--data-root",type=Path,default=c.ROOT);parser.add_argument("--plots",action="store_true");args=parser.parse_args()
 original=c.ROOT;data=args.data_root.resolve();items=[];allrows={};flat={};byname={}
 for path in sorted((data/"runs").glob("*/*/result.json")):
  v=json.loads(path.read_text());folder=path.parent;m=v["metadata"]
  assert v["result"]=="COMPLETE" and v["simulator_exit"]==0
  for filename,key in [("input.bin","input_sha256"),("weights.bin","weights_sha256"),("expected.bin","expected_sha256")]+([("scales.bin","scales_sha256")] if v["mode"]=="scaled" else []):
   assert c.sha(folder/filename)==m[key],(path,key)
  assert c.sha(folder/"output.bin")==v["output_sha256"]
  assert c.sha(folder/"retirement.bin.gz")==v["retirement_trace_sha256"]
  cfg=json.loads((folder/"configuration.json").read_text())
  assert cfg["ROUNDED_ACCUMULATION"] and cfg["GROUP_SCALE_YS"]==v["YS"]
  numerical,_=metrics(folder/"output.bin",folder/"expected.bin");v["metrics"]=numerical
  for key in ["arithmetic_bit_mismatches","uninitialized_output_updates","missing_output_states","final_retirement_output_mismatches"]:assert v["arithmetic"][key]==0
  assert json.loads((folder/"partial_reference_check.json").read_text())["delta_scale_multiset_match"]
  key=identity(v);assert key not in allrows
  allrows[key]=(folder,v);byname[folder.name]=(folder,v)
  combined=dict(v,**m,**numerical,**v["arithmetic"],strict_exact_diagnostic=v["exact_diagnostic"]["result"])
  flat[key]=combined
 summary=loadcsv(original/"summary.csv");selected=[]
 for row in summary:
  key=identity(row);compare(flat[key],row,key);selected.append(allrows[key])
 assert len(summary)==219
 counts=collections.Counter(v["suite"] for _,v in allrows.values())
 assert counts==dict(main=120,realistic=6,stress=72,direct_smoke=8,smoke=2,soc_crosscheck=11,stress_root_cause=6),counts
 main=[x for x in selected if x[1]["suite"]=="main"]
 temporary=original/"cache/archive-review";temporary.mkdir(parents=True,exist_ok=True)
 c.ROOT=temporary
 try:
  for filename,group,keys in [("by_precision_scaling.csv",selected,["suite","mode","precision"]),("by_gemm.csv",main,["case","mode","precision"]),("by_hardware.csv",main,["B","RF","YS","DMA_ID","mode","precision"])]:
   expected={tuple(r[k] for k in keys):r for r in loadcsv(original/filename)}
   computed=analyze.aggregate(group,keys)
   assert len(computed)==len(expected)
   for row in computed:compare(row,expected[tuple(str(row[k]) for k in keys)],filename)
  reproduced=[]
  if args.plots:
   analyze.plots(selected)
   for old in (original/"figures").glob("*.png"):
    new=temporary/"figures"/old.name
    assert c.sha(old)==c.sha(new),f"Reproduced PNG differs: {old.name}"
    reproduced.append(old.name)
 finally:c.ROOT=original
 root=original/"stress_root_cause"
 for row in loadcsv(root/"case_metrics.csv"):
  folder,v=byname[row["case"]];compare(v["metrics"],row,row["case"])
 for row in loadcsv(root/"conventional_comparison.csv"):
  folder,v=byname[row["case"]]
  actual=data/"stress_root_cause"/row["case"]/(row["method"]+".bin")
  numerical,_=metrics(actual,folder/"expected.bin");compare(numerical,row,(row["case"],row["method"]))
 nan=loadcsv(root/"first_nan_per_output.csv")
 assert len(nan)==280
 causes=collections.Counter(r["root_cause"] for r in nan)
 assert causes==dict(invalid_opposite_infinities_ADD=28,invalid_opposite_infinities_FMA=252)
 for row in nan:
  folder,v=byname[row["case"]];i=int(row["row"])*v["metadata"]["N"]+int(row["column"])
  actual=np.fromfile(folder/"output.bin",dtype="<u4");expected=np.fromfile(folder/"expected.bin",dtype="<u4")
  assert f"{int(actual[i]):08x}"==row["actual_bits"] and expected[i]==0
 assert sum(v["metrics"]["unexpected_nan"] for _,v in allrows.values())==280
 assert sum(v["metrics"]["unexpected_inf"] for _,v in allrows.values())==0
 original_ones=[v for _,v in allrows.values() if v["suite"]=="stress" and v["metrics"].get("relative_l2")==1]
 assert len(original_ones)==4 and all(v["precision"]==8 and v["case"].startswith("cancellation") for v in original_ones)
 assert all(c.sha(c.CY/path)==sha for path,sha in json.loads((original/"production_sources.json").read_text()).items())
 report=(original/"REPORT.md").read_text();stress=(original/"STRESS_TEST_ROOT_CAUSE.md").read_text()
 assert "280" in report and "280" in stress and "141,214,144" in report and "No new exact" in report
 result=dict(data_root=str(data),completed_cases=dict(counts),summary_cases_checked=len(summary),all_per_case_and_grouped_csv_metrics_match_raw=True,root_cause_cpu_comparisons=252,nan_outputs=280,nan_first_causes=dict(causes),unexpected_inf=0,original_100_percent_L2_cases=4,production_sources_unchanged=True,original_pngs_reproduced_byte_identically=reproduced,rounded_contract_mismatches=0)
 c.save(original/"archive_audit/numerical_consistency.json",result);print(json.dumps(result,indent=2))
if __name__=="__main__":main()
