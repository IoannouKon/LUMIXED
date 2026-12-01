#!/usr/bin/env python3
import collections,csv,json,os
from pathlib import Path
import common as c
from metrics import np,metrics
def write_csv(path,rows):
 if not rows:return
 keys=list(dict.fromkeys(k for row in rows for k in row))
 with path.open("w") as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def records():
 result=[]
 for p in sorted((c.ROOT/"runs").glob("*/*/result.json")):
  row=json.loads(p.read_text());folder=p.parent
  if row.get("result")=="COMPLETE":
   extended=folder/"metrics_extended.json";key=c.sha(c.ROOT/"metrics.py")
   old=json.loads(extended.read_text()) if extended.exists() else {}
   if old.get("analysis_source_sha256")!=key:
    m,outliers=metrics(folder/"output.bin",folder/"expected.bin")
    old=dict(analysis_source_sha256=key,policy_sha256=c.sha(c.ROOT/"POLICY.json"),metrics=m)
    for point in outliers:
     point["row"]=point["index"]//row["metadata"]["N"];point["column"]=point["index"]%row["metadata"]["N"]
    c.save(extended,old);c.save(folder/"outliers_extended.json",outliers)
   row["metrics"]=old["metrics"]
  result.append((folder,row))
 return result
def aggregate(items,keys):
 groups=collections.defaultdict(list)
 for folder,row in items:
  if row.get("result")=="COMPLETE":groups[tuple(row.get(k) for k in keys)].append((folder,row))
 result=[];tmp=c.ROOT/"cache/aggregation";tmp.mkdir(parents=True,exist_ok=True)
 for key,group in groups.items():
  for src,dst in [("output.bin","actual.bin"),("expected.bin","reference.bin")]:
   np.concatenate([np.fromfile(p/src,dtype="<u4") for p,_ in group]).tofile(tmp/dst)
  m,_=metrics(tmp/"actual.bin",tmp/"reference.bin")
  result.append(dict(zip(keys,key),cases=len(group),**m))
 return result
def plots(items):
 os.environ["MPLCONFIGDIR"]=str(c.ROOT/"cache/matplotlib")
 import matplotlib;matplotlib.use("Agg")
 import matplotlib.pyplot as plt
 plt.rcParams.update({"font.family":"DejaVu Serif","font.size":9,"axes.titlesize":10,"legend.fontsize":7,
  "axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42,"ps.fonttype":42,"lines.linewidth":1.3})
 out=c.ROOT/"figures";out.mkdir(exist_ok=True)
 def save(fig,name):
  for ext in ["pdf","svg","png"]:fig.savefig(out/f"{name}.{ext}",dpi=600,bbox_inches="tight")
  plt.close(fig)
 cfgs=[(4,4,4),(8,4,4),(8,8,2),(16,4,2)];shapes=["Q","K_V","O","GATE_UP","DOWN"]
 main={(v["B"],v["RF"],v["YS"],v["mode"],v["precision"],v["case"]):v for _,v in items if v.get("suite")=="main" and v.get("result")=="COMPLETE"}
 vmax=max([1.0]+[100-v["metrics"]["bit_exact_percent"] for v in main.values()])
 fig,axes=plt.subplots(2,3,figsize=(7.2,4.4),constrained_layout=True)
 for i,mode in enumerate(["unscaled","scaled"]):
  for j,bits in enumerate([8,4,2]):
   ax=axes[i,j];a=np.full((4,5),np.nan)
   for y,cfg in enumerate(cfgs):
    for x,shape in enumerate(shapes):
     row=main.get((*cfg,mode,bits,shape))
     if row:a[y,x]=100-row["metrics"]["bit_exact_percent"]
   im=ax.imshow(np.ma.masked_invalid(a),vmin=0,vmax=vmax,cmap="cividis",aspect="auto")
   ax.set_title(f"W{bits}; scaling {'ON' if mode=='scaled' else 'OFF'}")
   ax.set_xticks(range(5),["Q","K/V","O","Gate/Up","Down"],rotation=30,ha="right",fontsize=7)
   ax.set_yticks(range(4),[f"B{b}/RF{rf}/YS{ys}" for b,rf,ys in cfgs] if bits==8 else [],fontsize=7)
   for y in range(4):
    for x in range(5):
     if np.isfinite(a[y,x]):ax.text(x,y,f"{a[y,x]:.1f}",ha="center",va="center",fontsize=6,color="white" if a[y,x]<vmax*.55 else "black")
 fig.colorbar(im,ax=axes.ravel().tolist(),shrink=.75,label="Bitwise differences from exact reference (%)")
 save(fig,"main_bit_mismatch")
 palette={8:"#0072B2",4:"#D55E00",2:"#009E73"}
 fig,axes=plt.subplots(1,2,figsize=(7.2,3.1),constrained_layout=True)
 for ax,suite in zip(axes,["main","realistic"]):
  for bits in [8,4,2]:
   for mode in ["unscaled","scaled"]:
    arrays=[]
    for folder,row in items:
     if row.get("result")!="COMPLETE" or (row["suite"],row["precision"],row["mode"])!=(suite,bits,mode):continue
     u=np.fromfile(folder/"output.bin",dtype="<u4").astype(np.int64);v=np.fromfile(folder/"expected.bin",dtype="<u4").astype(np.int64)
     finite=((u&0x7f800000)!=0x7f800000)&((v&0x7f800000)!=0x7f800000);u=u[finite];v=v[finite]
     ku=np.where(u>>31,0x80000000-(u&0x7fffffff),0x80000000+u);kv=np.where(v>>31,0x80000000-(v&0x7fffffff),0x80000000+v)
     arrays.append(np.abs(ku-kv))
    if not arrays:continue
    a=np.concatenate(arrays);values,count=np.unique(a,return_counts=True);tail=(len(a)-np.cumsum(count))/len(a);good=tail>0
    label=f"W{bits}, {'ON' if mode=='scaled' else 'OFF'}"
    if good.any():ax.step(values[good],tail[good],where="post",color=palette[bits],linestyle="-" if mode=="scaled" else "--",label=label)
    else:ax.plot([],[],color=palette[bits],linestyle="-" if mode=="scaled" else "--",label=label+": all 0 ULP")
  ax.set_xscale("symlog",linthresh=1);ax.set_yscale("log");ax.set_ylim(1e-6,1.05)
  ax.set_xlabel("ULP distance, t");ax.set_ylabel("Fraction with ULP distance > t")
  ax.set_title("Archived synthetic inputs" if suite=="main" else "Native captured operands");ax.grid(alpha=.2)
  if ax.get_legend_handles_labels()[0]:ax.legend()
 save(fig,"ulp_error_survival")
 # Stress results keep unexpected nonfinite outputs visible, separate from finite-pair errors.
 patterns=["cancellation","exponent_gap","rounding_ties","subnormals","finite_intermediate_overflow","gaussian"]
 fig,axes=plt.subplots(2,3,figsize=(7.2,4.5),constrained_layout=True)
 for ax,pattern in zip(axes.ravel(),patterns):
  for bits in [8,4,2]:
   values=[]
   for i,g in enumerate([0,32,64,128]):
    row=next((v for _,v in items if v.get("result")=="COMPLETE" and v["suite"]=="stress" and v["precision"]==bits and v["case"]==f"{pattern}_G{g}"),None)
    m=row.get("metrics",{}) if row else {};bad=m.get("unexpected_nan",0)+m.get("unexpected_inf",0)
    values.append(np.nan if bad else m.get("max_abs",np.nan))
    if bad:ax.text(i,.75-.13*[8,4,2].index(bits),f"W{bits}: {bad} nonfinite",transform=ax.get_xaxis_transform(),ha="center",fontsize=5.5,color=palette[bits])
   ax.plot(range(4),values,color=palette[bits],marker="o",markersize=3,label=f"W{bits}")
  ax.set_title(pattern.replace("_"," "),fontsize=8);ax.set_xticks(range(4),["OFF","G32","G64","G128"])
  ax.set_yscale("symlog",linthresh=1e-44);ax.set_ylabel("Maximum absolute error");ax.grid(alpha=.2)
 axes[0,0].legend();save(fig,"stress_error_and_nonfinite")
def report(items,pooled):
 completed=[row for _,row in items if row.get("result")=="COMPLETE"];fail=[(p,v) for p,v in items if v.get("result")!="COMPLETE"]
 counts=collections.Counter(row["suite"] for row in completed)
 checks=[json.loads((p/"partial_reference_check.json").read_text()) for p,_ in items if (p/"partial_reference_check.json").exists()]
 coverage=dict(main_completed=counts["main"],main_required=120,realistic_completed=counts["realistic"],realistic_required=6,
  stress_completed=counts["stress"],stress_required=72,recorded_failed=len(fail),
  retirement_updates=sum(v.get("arithmetic",{}).get("retirement_steps",0) for v in completed),
  retirement_mismatches=sum(v.get("arithmetic",{}).get("arithmetic_bit_mismatches",0) for v in completed),
  strict_exact_main_failures=sum(v.get("suite")=="main" and v.get("exact_diagnostic",{}).get("result")=="FAIL" for v in completed),
  subtotal_cases=len(checks),subtotal_mismatches=sum(not v["delta_scale_multiset_match"] for v in checks))
 c.save(c.ROOT/"coverage.json",coverage)
 lines=["# Rounded LUMIXED numerical accuracy","",
  f"Main sweep complete: **{counts['main']}/120**. Native capture cases: **{counts['realistic']}/6**. Stress cases: **{counts['stress']}/72**. Recorded execution/arithmetic failures: **{len(fail)}**.",
  "", "Source: 19e3ea2e; branch experiment/rounded-numerical-accuracy. Production RTL and previous archives are unchanged.",
  "", "## Method","",
  "All 120 primary cases use the unchanged generated accelerator including controller, DMA, group engine and output SRAM, driven by a deterministic ordered TileLink responder with fixed six-cycle response latency and A ready asserted. RoCC command fields match the existing C API. This is a numerical RTL evaluation, not a full-system timing rerun. A supplementary full-SoC subset is retained under soc_crosscheck; its common unscaled outputs are compared separately. Group-fragment arbitration order may depend on memory timing, so these numerical distributions apply to the stated profile.", "", "FP32 activation/output, R4, ID8; geometries B/RF/YS = 4/4/4, 8/4/4, 8/8/2, 16/4/2. GROUP_SCALE_YS=YS. Each geometry runs W8/W4/W2 over five Qwen-shaped GEMMs, with scaling OFF and deferred FP16 scaling ON. Main G=32 for W8/W4 and G=64 for W2. Capacity R4/K3072/N3072 is fixed. Archived exact outputs are reused only after input, weight and scale hashes and configuration/arithmetic provenance match.",
  "", "Unscaled rounded mode performs FP32 RNE conversion of each exact bank-reduced subtotal followed by FP32 addition. Scaled rounded mode rounds the bank fragment, widens the FP16 scale exactly, then performs FP32 FMA into the running sum. Exact accumulation instead rounds once after the full mathematical sum. POLICY.json predates the full sweep. verify_rounded_log() uses atol=rtol=0 as a strict exact-match diagnostic; its FAIL is distinct from an RTL arithmetic failure. No acceptance tolerance was tuned.",
  "", "## Main results","",
  "| Scale | Weights | Cases | Bit exact % | Mean abs | RMSE | Relative L2 | P99 ULP | Max ULP |",
  "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
 for v in pooled:
  if v["suite"]!="main":continue
  def f(k):return f"{v[k]:.6g}" if v.get(k) is not None else "undefined"
  lines.append(f"| {v['mode']} | W{v['precision']} | {v['cases']} | {f('bit_exact_percent')} | {f('mean_abs')} | {f('rmse')} | {f('relative_l2')} | {f('ulp_p99')} | {f('ulp_max')} |")
 lines+=["", "### Native captured operands", "",
  "| Scale | Weights | Bit exact % | Maximum absolute error | Relative L2 | P99 ULP | Max ULP |",
  "|---|---|---:|---:|---:|---:|---:|"]
 for v in pooled:
  if v["suite"]!="realistic":continue
  def f(k):return f"{v[k]:.6g}" if v.get(k) is not None else "undefined"
  lines.append(f"| {v['mode']} | W{v['precision']} | {f('bit_exact_percent')} | {f('max_abs')} | {f('relative_l2')} | {f('ulp_p99')} | {f('ulp_max')} |")
 lines+=["",
  "summary.csv reports every GEMM/configuration measurement. by_gemm.csv, by_hardware.csv and by_precision_scaling.csv pool individual output elements rather than averaging per-matrix metrics. Measurements sharing inputs are correlated and are not treated as independent samples.",
  "",
  f"Observed running updates independently replayed: **{coverage['retirement_updates']:,}**; finite-bit/class arithmetic mismatches: **{coverage['retirement_mismatches']}**. Operand-derived subtotal checks: **{len(checks)}** cases, **{coverage['subtotal_mismatches']}** mismatched multisets.",
  "", "A simulation-only SV bind/DPI observer records actual retirement order, incoming rounded delta/scale and written SRAM values. Independent host IEEE FP32 add/fmaf replay uses RNE with FTZ/DAZ disabled; 12,000 arbitrary/edge operations were checked against Python exact-integer arithmetic. Operand-derived references additionally verify all incoming delta/scale multisets per output; actual arbitration order is covered by replay. Exact int64 lattice arithmetic is used only after verifying magnitude/lattice bounds; arbitrary-precision Python handles other inputs. NaN classification is checked and payload differences are reported separately, not claimed bit-exact.",
  "", "## Realistic inputs, outliers and limitations","",
  "Native operands replay the saved CPU llama.cpp Qwen3-0.6B Q8_0/Q4_0/Q2_0 R4/K1024/N1024 captures. Their exact mathematical baselines are recomputed from the same bytes. Native llama.cpp outputs remain provenance, not the exact baseline: its kernels may internally quantize activations. Unscaled capture-operand replays intentionally omit scales and are not model-layer inference outputs.",
  "", "The archived synthetic inputs lie on a bounded 1/4096 lattice and use power-of-two scales, potentially masking rounding effects. Separate Gaussian, cancellation, exponent-gap, rounding-tie, subnormal and finite-intermediate-overflow tests cover G32/G64/G128. GEMM-level numerical results do not establish end-to-end model accuracy or justify blanket negligible-error claims.",
  "", "| Suite / case | Weights / scale | Unexpected NaN | Unexpected Inf |","|---|---|---:|---:|"]
 for v in completed:
  m=v["metrics"]
  if m["unexpected_nan"]+m["unexpected_inf"]:lines.append(f"| {v['suite']}/{v['case']} | W{v['precision']} / {v['mode']} | {m['unexpected_nan']} | {m['unexpected_inf']} |")
 cancellation=[v for v in completed if v["suite"]=="stress" and v["case"].startswith("cancellation")]
 if cancellation:
  worst=max(cancellation,key=lambda v:v["metrics"].get("relative_l2") or 0)
  m=worst["metrics"]
  lines += ["", f"Cancellation stress reached relative L2 error {m['relative_l2']:.6g} (100% when equal to 1), with maximum absolute error {m['max_abs']:.9g}. This is a substantial numerical deviation, not an RTL replay mismatch. Per-case CSVs retain every precision and group size."]
 lines+=["", "Unexpected nonfinite outputs with finite exact references are numerical failures against exact accumulation, even when rounded-order replay agrees. nonfinite_outputs.csv and per-case outliers.json retain their coordinates/details. Finite-only metrics are always accompanied by finite-pair coverage and NaN/Inf counts.", "", "### Recorded execution/arithmetic failures",""]
 lines.extend([f"- {p.relative_to(c.ROOT)}: {v.get('error','incomplete')}" for p,v in fail] or ["No recorded failures in completed cases. Coverage above determines whether the requested evaluation is finished."])
 lines+=["", "## Definitions","",
  "RMSE and absolute statistics use finite pairs. NRMSE=RMSE/reference range; relative L2=error L2/reference L2. Undefined zero denominators are null. Relative percentiles exclude |reference| <= max(float32 minimum normal, 1e-6*RMS(reference)); zero/near-zero counts include all finite references, including those with nonfinite actual results; finite-pair absolute errors and near-zero unexpected-nonfinite counts are separate. This is an analysis partition, not a relaxed tolerance. Quantiles use linear interpolation. ULP distance uses monotone finite encodings with signed zeros collapsed; bit-match percentages retain signed-zero distinctions. Cosine uses float64 and is undefined for a zero norm.",
  "", "## Reproduction","",
  "Use the prepared .conda-env Python, not the system Python ABI. From this directory run selftest.py, worker_direct.py A and B (separate processes), extras_direct.py, verify_partials.py, audit.py, then analyze.py. Each is executable with /home/kioannou/Projects/chipyard-workspace/chipyard/.conda-env/bin/python3.",
  "", "Private builds reuse installed firtool 1.75.0, Scala/Chisel classpath and GCC13 soft-float HTIF runtime. cache/sources freezes RTL and production_sources.json records hashes. Each case retains operand/reference/output bytes, metadata, input hashes, ELF, commands, raw simulator log, helper-compatible text log and compressed retirement trace. No synthesis or performance optimization was run. Figures are PDF/SVG and 600-dpi PNG; they must be read with the coverage and failure counts."]
 lines += ["", "Incomplete full-SoC runs were interrupted during the harness transition; partial traces/logs and reasons remain under interrupted_pilot/ and interrupted_soc/. Completed full-SoC results retain original_result.json and their raw evidence. Initial observer binding was adapted to a pruned unscaled scale port; an initial direct-driver queue/completion distinction was corrected and its failure log is retained under harness_setup_failures/. Neither required a DUT edit or tolerance change. Final metric extensions are saved as versioned sidecars, preserving original per-run result.json."]
 (c.ROOT/"REPORT.md").write_text("\n".join(lines)+"\n")
def main():
 items=records()
 per_case=[]
 for folder,row in items:
  meta=row["metadata"]
  flat={k:row.get(k) for k in ["suite","case","B","RF","YS","DMA_ID","mode","precision","result","simulator_exit"]}
  flat.update({k:meta.get(k) for k in ["R","K","N","G","input_sha256","weights_sha256","scales_sha256","expected_sha256"]})
  flat.update(row.get("metrics",{}));flat.update(row.get("arithmetic",{}))
  flat["strict_exact_diagnostic"]=row.get("exact_diagnostic",{}).get("result")
  flat["output_sha256"]=row.get("output_sha256");flat["error"]=row.get("error")
  per_case.append(flat)
 write_csv(c.ROOT/"summary.csv",per_case)
 pooled=aggregate(items,["suite","mode","precision"]);write_csv(c.ROOT/"by_precision_scaling.csv",pooled)
 main=[x for x in items if x[1]["suite"]=="main"]
 write_csv(c.ROOT/"by_gemm.csv",aggregate(main,["case","mode","precision"]))
 write_csv(c.ROOT/"by_hardware.csv",aggregate(main,["B","RF","YS","DMA_ID","mode","precision"]))
 bad=[]
 for folder,v in items:
  if not (folder/"output.bin").exists():continue
  a=np.fromfile(folder/"output.bin",dtype="<u4");ref=np.fromfile(folder/"expected.bin",dtype="<u4")
  for i in np.flatnonzero(~np.isfinite(a.view("<f4"))):
   bad.append(dict(suite=v["suite"],case=v["case"],precision=v["precision"],mode=v["mode"],row=int(i)//v["metadata"]["N"],column=int(i)%v["metadata"]["N"],
    actual_bits=f"{int(a[i]):08x}",reference_bits=f"{int(ref[i]):08x}",reference_finite=bool(np.isfinite(ref.view("<f4")[i]))))
 write_csv(c.ROOT/"nonfinite_outputs.csv",bad);plots(items);report(items,pooled)
 print((c.ROOT/"coverage.json").read_text(),flush=True)
if __name__=="__main__":main()
