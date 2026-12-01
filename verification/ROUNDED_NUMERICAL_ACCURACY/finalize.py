#!/usr/bin/env python3
"""Finalize paper excerpt and portable source/artifact hash manifest."""
import csv,json
import common as c
def main():
 rows=list(csv.DictReader((c.ROOT/"by_precision_scaling.csv").open()))
 coverage=json.loads((c.ROOT/"coverage.json").read_text())
 audit=json.loads((c.ROOT/"audit.json").read_text())
 assert coverage["main_completed"]==120 and coverage["realistic_completed"]==6 and coverage["stress_completed"]==72
 assert coverage["recorded_failed"]==coverage["retirement_mismatches"]==coverage["subtotal_mismatches"]==0
 assert coverage["subtotal_cases"]==audit["payload_hashes_checked_cases"]==219
 lines=["# Numerical accuracy of rounded accumulation", "",
 "We evaluated FP32 running accumulation against exact accumulation with final FP32 rounding in 120 Verilator GEMMs: four bank/table/row geometries, three signed weight precisions, five Qwen-shaped projections, and scaling disabled or deferred FP16 group scaling enabled. Every element was captured. Archived exact outputs were reused after byte hashes and configuration provenance were matched. The unchanged accelerator RTL was driven through RoCC and an ordered TileLink responder with fixed six-cycle latency; these results are conditional on this memory/retirement profile. Eleven supplementary unscaled full-SoC GEMMs produced byte-identical outputs to the direct harness.", "",
 "| Scaling | Weight precision | Output bit matches (%) | Relative L2 error | P99 ULP | Maximum ULP |",
 "|---|---|---:|---:|---:|---:|"]
 for v in rows:
  if v["suite"]=="main":
   lines.append(f"| {v['mode']} | W{v['precision']} | {float(v['bit_exact_percent']):.4f} | {float(v['relative_l2']):.4g} | {float(v['ulp_p99']):.4g} | {int(float(v['ulp_max']))} |")
 lines+=["", "These are element-pooled statistics, with shared inputs across geometries. W4/W2 were bit-exact on the archived synthetic corpus, whose bounded dyadic activations and power-of-two scales favor exactness. This observation did not generalize to six replays of native Qwen3-0.6B KV operands: output bit matches ranged from 9.50% to 32.76%, and relative L2 errors ranged from 8.26e-8 to 3.06e-7. These are GEMM comparisons, not end-to-end inference-quality measurements; the unscaled native replays deliberately omit model scales.", "",
 "Seventy-two additional stress experiments varied precision, group size (32/64/128), cancellation, exponent gaps, rounding ties, subnormal values and intermediate overflow. Cancellation produced relative L2 error up to 1.0 and maximum absolute error 2^47. Ten intermediate-overflow cases produced 280 NaN outputs despite finite exact references; no unexpected infinity was recorded. Thus finite-input rounded accumulation is not universally numerically interchangeable with exact accumulation.", "",
 f"Independent ordered FP32 add/FMA replay checked {coverage['retirement_updates']:,} observed updates without finite-bit/class arithmetic mismatch. Operand-derived exact subtotal and scale multiset checks passed for all {coverage['subtotal_cases']} completed primary/supplementary cases. Host arithmetic was crosschecked against a Python arbitrary-precision reference on 12,000 random and edge operations. This separates correct implementation of the rounded arithmetic from its deviations against exact accumulation. NaN payload identity is not claimed.", "",
 "All tolerance and near-zero policies were frozen before the sweep; no tolerance was adjusted after measurement. Relative percentiles exclude explicitly counted near-zero references, and nonfinite failures are reported separately from finite-pair statistics. No performance or synthesis benefit is inferred from this numerical experiment. The limited native-capture coverage and fixed memory profile constrain generalization. See REPORT.md, POLICY.json, summary.csv, FIGURE_CAPTIONS.md and raw per-case evidence for reproduction."]
 (c.ROOT/"PAPER_SECTION.md").write_text("\n".join(lines)+"\n")
 files=[]
 for path in sorted(c.ROOT.rglob("*")):
  if not path.is_file():continue
  rel=path.relative_to(c.ROOT)
  if any(x in {"build","cache","__pycache__"} for x in rel.parts):continue
  if rel.name=="artifact_manifest.json":continue
  files.append(dict(path=str(rel),bytes=path.stat().st_size,sha256=c.sha(path)))
 c.save(c.ROOT/"artifact_manifest.json",dict(source_revision="19e3ea2e",branch="experiment/rounded-numerical-accuracy",
  files=files,files_count=len(files),scope="Experimental sources, frozen references, raw evidence, tables, reports and figures; private build/cache excluded"))
 print(json.dumps(dict(manifest_files=len(files),coverage=coverage,audit=audit),indent=2))
if __name__=="__main__":main()
