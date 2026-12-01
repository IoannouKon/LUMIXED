# Rounded LUMIXED numerical accuracy

Main sweep complete: **120/120**. Native capture cases: **6/6**. Stress cases: **72/72**. Recorded execution/arithmetic failures: **0**.

Source: 19e3ea2e; branch experiment/rounded-numerical-accuracy. Production RTL and previous archives are unchanged.

## Method

All 120 primary cases use the unchanged generated accelerator including controller, DMA, group engine and output SRAM, driven by a deterministic ordered TileLink responder with fixed six-cycle response latency and A ready asserted. RoCC command fields match the existing C API. This is a numerical RTL evaluation, not a full-system timing rerun. A supplementary full-SoC subset is retained under soc_crosscheck; its common unscaled outputs are compared separately. Group-fragment arbitration order may depend on memory timing, so these numerical distributions apply to the stated profile.

FP32 activation/output, R4, ID8; geometries B/RF/YS = 4/4/4, 8/4/4, 8/8/2, 16/4/2. GROUP_SCALE_YS=YS. Each geometry runs W8/W4/W2 over five Qwen-shaped GEMMs, with scaling OFF and deferred FP16 scaling ON. Main G=32 for W8/W4 and G=64 for W2. Capacity R4/K3072/N3072 is fixed. Archived exact outputs are reused only after input, weight and scale hashes and configuration/arithmetic provenance match.

Unscaled rounded mode performs FP32 RNE conversion of each exact bank-reduced subtotal followed by FP32 addition. Scaled rounded mode rounds the bank fragment, widens the FP16 scale exactly, then performs FP32 FMA into the running sum. Exact accumulation instead rounds once after the full mathematical sum. POLICY.json predates the full sweep. verify_rounded_log() uses atol=rtol=0 as a strict exact-match diagnostic; its FAIL is distinct from an RTL arithmetic failure. No acceptance tolerance was tuned.

## Exact-reference origin

No new exact-accumulation RTL simulations were executed. The 120 main references reuse Python expected.bin values from existing verification archives; finalization additionally confirmed all 120 are byte-identical to their archived exact-RTL output.bin values. The native-input, stress and focused references were computed using Python arbitrary-precision arithmetic with final FP32 RNE. Supplementary SoC runs use rounded mode, not a newly executed exact reference. See EXACT_REFERENCE_PROVENANCE.md and archive_audit/exact_reference_provenance.csv for per-case provenance.

## Main results

| Scale | Weights | Cases | Bit exact % | Mean abs | RMSE | Relative L2 | P99 ULP | Max ULP |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| scaled | W2 | 20 | 100 | 0 | 0 | 0 | 0 | 0 |
| scaled | W4 | 20 | 100 | 0 | 0 | 0 | 0 | 0 |
| scaled | W8 | 20 | 59.5772 | 1.75064e-06 | 4.24671e-06 | 2.57212e-07 | 24 | 14336 |
| unscaled | W2 | 20 | 100 | 0 | 0 | 0 | 0 | 0 |
| unscaled | W4 | 20 | 100 | 0 | 0 | 0 | 0 | 0 |
| unscaled | W8 | 20 | 97.6051 | 2.50246e-05 | 0.000216151 | 1.34781e-07 | 2 | 384 |

### Native captured operands

| Scale | Weights | Bit exact % | Maximum absolute error | Relative L2 | P99 ULP | Max ULP |
|---|---|---:|---:|---:|---:|---:|
| scaled | W2 | 32.7637 | 1.19209e-07 | 8.26327e-08 | 35.2 | 2696 |
| scaled | W4 | 22.3145 | 1.78814e-07 | 1.10837e-07 | 81.1 | 3928 |
| scaled | W8 | 9.49707 | 4.76837e-07 | 3.06384e-07 | 224.2 | 1802 |
| unscaled | W2 | 15.3564 | 3.8147e-06 | 1.84063e-07 | 94 | 8973 |
| unscaled | W4 | 12.8174 | 3.8147e-05 | 2.23551e-07 | 104.1 | 1100 |
| unscaled | W8 | 11.2549 | 0.000976562 | 2.2261e-07 | 130.1 | 11231 |

summary.csv reports every GEMM/configuration measurement. by_gemm.csv, by_hardware.csv and by_precision_scaling.csv pool individual output elements rather than averaging per-matrix metrics. Measurements sharing inputs are correlated and are not treated as independent samples.

Observed running updates independently replayed: **141,214,144**; finite-bit/class arithmetic mismatches: **0**. Operand-derived subtotal checks: **219** cases, **0** mismatched multisets.

A simulation-only SV bind/DPI observer records actual retirement order, incoming rounded delta/scale and written SRAM values. Independent host IEEE FP32 add/fmaf replay uses RNE with FTZ/DAZ disabled; 12,000 arbitrary/edge operations were checked against Python exact-integer arithmetic. Operand-derived references additionally verify all incoming delta/scale multisets per output; actual arbitration order is covered by replay. Exact int64 lattice arithmetic is used only after verifying magnitude/lattice bounds; arbitrary-precision Python handles other inputs. NaN classification is checked and payload differences are reported separately, not claimed bit-exact.

## Realistic inputs, outliers and limitations

Native operands replay the saved CPU llama.cpp Qwen3-0.6B Q8_0/Q4_0/Q2_0 R4/K1024/N1024 captures. Their exact mathematical baselines are recomputed from the same bytes. Native llama.cpp outputs remain provenance, not the exact baseline: its kernels may internally quantize activations. Unscaled capture-operand replays intentionally omit scales and are not model-layer inference outputs.

The archived synthetic inputs lie on a bounded 1/4096 lattice and use power-of-two scales, potentially masking rounding effects. Separate Gaussian, cancellation, exponent-gap, rounding-tie, subnormal and finite-intermediate-overflow tests cover G32/G64/G128. GEMM-level numerical results do not establish end-to-end model accuracy or justify blanket negligible-error claims.

| Suite / case | Weights / scale | Unexpected NaN | Unexpected Inf |
|---|---|---:|---:|
| stress/finite_intermediate_overflow_G128 | W2 / scaled | 28 | 0 |
| stress/finite_intermediate_overflow_G32 | W2 / scaled | 28 | 0 |
| stress/finite_intermediate_overflow_G64 | W2 / scaled | 28 | 0 |
| stress/finite_intermediate_overflow_G128 | W4 / scaled | 28 | 0 |
| stress/finite_intermediate_overflow_G32 | W4 / scaled | 28 | 0 |
| stress/finite_intermediate_overflow_G64 | W4 / scaled | 28 | 0 |
| stress/finite_intermediate_overflow_G128 | W8 / scaled | 28 | 0 |
| stress/finite_intermediate_overflow_G32 | W8 / scaled | 28 | 0 |
| stress/finite_intermediate_overflow_G64 | W8 / scaled | 28 | 0 |
| stress/finite_intermediate_overflow_G0 | W8 / unscaled | 28 | 0 |

Cancellation stress reached relative L2 error 1 (100% when equal to 1), with maximum absolute error 1.40737488e+14. This is a substantial numerical deviation, not an RTL replay mismatch. Per-case CSVs retain every precision and group size.

Unexpected nonfinite outputs with finite exact references are numerical failures against exact accumulation, even when rounded-order replay agrees. nonfinite_outputs.csv and per-case outliers.json retain their coordinates/details. Finite-only metrics are always accompanied by finite-pair coverage and NaN/Inf counts.

### Recorded execution/arithmetic failures

No recorded failures in completed cases. Coverage above determines whether the requested evaluation is finished.

## Definitions

RMSE and absolute statistics use finite pairs. NRMSE=RMSE/reference range; relative L2=error L2/reference L2. Undefined zero denominators are null. Relative percentiles exclude |reference| <= max(float32 minimum normal, 1e-6*RMS(reference)); zero/near-zero counts include all finite references, including those with nonfinite actual results; finite-pair absolute errors and near-zero unexpected-nonfinite counts are separate. This is an analysis partition, not a relaxed tolerance. Quantiles use linear interpolation. ULP distance uses monotone finite encodings with signed zeros collapsed; bit-match percentages retain signed-zero distinctions. Cosine uses float64 and is undefined for a zero norm.

## Reproduction

Use the prepared .conda-env Python, not the system Python ABI. From this directory run selftest.py, worker_direct.py A and B (separate processes), extras_direct.py, verify_partials.py, audit.py, then analyze.py. Each is executable with /home/kioannou/Projects/chipyard-workspace/chipyard/.conda-env/bin/python3.

Private builds reuse installed firtool 1.75.0, Scala/Chisel classpath and GCC13 soft-float HTIF runtime. cache/sources freezes RTL and production_sources.json records hashes. Each case retains operand/reference/output bytes, metadata, input hashes, ELF, commands, raw simulator log, helper-compatible text log and compressed retirement trace. No synthesis or performance optimization was run. Figures are PDF/SVG and 600-dpi PNG; they must be read with the coverage and failure counts.

Incomplete full-SoC runs were interrupted during the harness transition; partial traces/logs and reasons remain under interrupted_pilot/ and interrupted_soc/. Completed full-SoC results retain original_result.json and their raw evidence. Initial observer binding was adapted to a pruned unscaled scale port; an initial direct-driver queue/completion distinction was corrected and its failure log is retained under harness_setup_failures/. Neither required a DUT edit or tolerance change. Final metric extensions are saved as versioned sidecars, preserving original per-run result.json.

## Final archived scope

The original summary.csv and pooled tables retain 219 completed cases: 120 main, 6 native-input, 72 stress, 8 direct smoke, 2 earlier SoC smoke and 11 full-SoC crosschecks. The six later focused root-cause cases are separate in runs/stress_root_cause/ and stress_root_cause/case_metrics.csv; they are not silently added to the original denominator. STRESS_TEST_ROOT_CAUSE.md diagnoses all 280 NaNs and the additional range-bounded cancellation examples.

Raw evidence is losslessly content-deduplicated into archives/evidence-*.tar.gz. archives/evidence_index.json maps every retained logical path and SHA-256 to ordered content chunks; package_evidence.py restores original bytes, including original compressed retirement traces. Compiled ELFs/executables and build caches are excluded; their historical hashes remain in manifests and exclusion records. README.md documents extraction, CPU-only validation and isolated numerical/plot reproduction. No source RTL or archived baseline result was changed.
