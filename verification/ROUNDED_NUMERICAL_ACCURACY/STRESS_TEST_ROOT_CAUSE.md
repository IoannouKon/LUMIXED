# Numerical stress-test root cause

**Recommendation: freeze the RTL for the JSA paper as an explicitly approximate, optional rounded-accumulation architecture, retaining exact accumulation.** These failures do not require an RTL bug fix. Do not claim numerical equivalence, universal finite-input safety, or negligible model-quality impact. Magnitude bounds alone cannot prevent cancellation.

## Scope

Source 19e3ea2e, branch experiment/rounded-numerical-accuracy. This investigation reprocessed the saved 72 stress and six native-input cases, replayed their arithmetic, and ran only **six additional small cancellation GEMMs** using existing Verilator binaries. No full campaign rerun, production RTL edit, synthesis, tolerance change, or replacement of previous results occurred.

Stress geometry: B8/RF4/YS4, ID8, FP32, R4/K384/N8. Retirement traces retain the original order under the documented fixed-six-cycle TileLink responder; order-sensitive conclusions apply to that profile.

## All 280 NaNs: overflow followed by infinity cancellation

Each affected case has 28 NaNs: four rows × seven nonzero-weight columns. The zero-weight control column remains zero.

| Configuration | Cases | Final NaNs | First invalid operation |
|---|---:|---:|---|
| W8, scaling OFF | 1 | 28 | ADD of opposite infinities |
| W8, deferred G32/G64/G128 | 3 | 84 | Infinite fragment × 1 plus opposite infinity |
| W4, deferred G32/G64/G128 | 3 | 84 | Same FMA invalid operation |
| W2, deferred G32/G64/G128 | 3 | 84 | Same FMA invalid operation |
| W4/W2, scaling OFF | 2 | 0 | Bank reduction cancels before conversion |

Inputs are finite ±F, with F=0x7f7fffff=3.4028234663852886e38, alternating 32 positive and 32 negative values. Nonzero columns have weights ±1; scales are one. All corresponding exact mathematical outputs and saved reference words are **finite +0 (00000000)**: 192 positive and 192 negative terms cancel.

The causal chain is: an exact wide-integer subtotal exceeds FP32 range → subtotal RNE conversion emits signed infinity → a later opposite infinity meets the running infinity → IEEE ADD/FMA returns NaN → subsequent updates propagate it.

Independent operand reconstruction accounts for **11,536** subtotal-to-infinity conversions: 5,768 positive and 5,768 negative. W8 unscaled subtotals are ±8F; scaled W8 fragments are ±4F. Overflowing W4/W2 scaled fragments have magnitudes 16F or 32F. Every observed infinite delta is accounted for.

| First-NaN/root classification | Output count |
|---|---:|
| Opposite-infinity ADD | 28 |
| Opposite-infinity FMA | 252 |
| Zero × infinity | 0 |
| NaN input/scale | 0 |
| First infinity from finite-operand accumulator overflow | 0 |
| Unexplained special-value handling / observed RTL defect | 0 |

All 280 histories first become infinite at subtotal conversion. There are **280 first invalid operations and 9,968 subsequent NaN-propagating updates**; updates must not be confused with output counts.

### Representative observed operations

Row 0, column 1, overflow-pattern cases; hexadecimal IEEE FP32 words:

| Mode | Cycle | Operation → result |
|---|---:|---|
| W8 OFF | 379 | ADD(7f800000, 00000000) → 7f800000 |
| W8 OFF | 790 | ADD(ff800000, 7f800000) → 7fc00000 |
| W8 G32 | 421 | FMA(7f800000, 3f800000, 00000000) → 7f800000 |
| W8 G32 | 856 | FMA(ff800000, 3f800000, 7f800000) → 7fc00000 |

[First-NaN diagnosis](stress_root_cause/first_nan_per_output.csv) lists the exact operation for **every one of the 280 outputs**, including case, precision, G, row/column, update index, cycle, operand/result bits, first-infinity origin, and reference bits. [Full traces](stress_root_cause/arithmetic_traces.csv) preserve all updates in overflow and cancellation cases.

Source inspection agrees: FixedToFP32 emits infinity on finite overflow; FP32AccumulatorAdd/FMA use HardFloat RNE arithmetic and canonicalize NaNs to 7fc00000. Independent Python integer IEEE replay matches every recorded result bit in this focused trace set. This explains the observed failures, rather than proving all possible special-value behavior.

## Cancellation: why relative L2 reaches 100%

Four original cases reach relative L2=1: **W8 OFF and W8 deferred G32/G64/G128**. Every nonzero exact output becomes zero. W4/W2 also lose most of the residual: relative L2=0.96875 OFF and 0.875 deferred.

Each K96 block contains 32 × 2^24, then 32 × 1, then 32 × -2^24, repeated four times. Row factors are 1, -1, 2^-40, 2^40; column signs are ±1. Exact nonzero output magnitudes are 128 times the row magnitude. Maximum activation magnitude is **2^64≈1.84467e19**. Maximum exact output/absolute error is **2^47=140,737,488,355,328**; the smallest nonzero exact output magnitude is 2^-33. No overflow is involved.

For unscaled W8 row 0, column 1:

| Observed updates / cycles | Incoming subtotal | Running result |
|---|---:|---:|
| Four large updates, 379–382 | each 2^27 | 2^29 |
| Four small updates, 790–793 | each 8 | still 2^29 |
| Four negative updates, 1201–1204 | each -2^27 | 0 |

Upward FP32 spacing at 2^29 is 64. Each RNE(2^29+8) discards eight. Removing the large terms cannot restore those bits. Repetition yields zero instead of 128. Scaled W8 uses small fragments of four, lost in the same way by FMA(4,1,2^29). Here subtotals are exactly representable; running accumulation causes the loss.

The condition number sum(abs(terms))/abs(sum(terms)) is **2^25+1**. Scaling all terms down preserves this ill-conditioning. Relative L2=1 means complete loss relative to the exact residual; it does not necessarily imply large absolute error.

## Conventional FP32 comparisons

Host C++ references used identical operand bytes in increasing K order: separately rounded multiply/add; explicit FP32 fmaf; and group-dot FMA followed by scale FMA. Scaled serial references form dequantized weights first. These INT8-or-narrower × finite-FP16 weight products are exact in FP32 for these data. RNE is explicit, FTZ/DAZ disabled, contraction disabled for the separate path, and fast-math disabled.

| Original 12 overflow-pattern cases | Unexpected NaNs | Unexpected infinities |
|---|---:|---:|
| Serial separate FP32 multiply/add | 0 | 336 |
| Serial FP32 FMA | 0 | 336 |
| Group-dot FMA then scale FMA | 84 | 252 |
| LUMIXED rounded | 280 | 0 |

Serial accumulation overflows early and stays at one infinity: adding an opposite **finite** term cannot cancel it. Group-dot G32 generates both infinities and hence NaNs. LUMIXED's independently rounded fragments likewise expose both signs. FMA avoids product rounding but cannot recover an already infinite fragment or previously lost running-sum bits.

Both serial methods reach relative L2=1 on all original cancellation cases, across W8/W4/W2. Group-dot order changes the loss: for W8, relative L2=1 at G32, 0.75 at G64, and 0.25 at G128. Conventional FP32 therefore exhibits related failures, although different reduction orders need not produce identical bits or nonfinite classes.

There are **252 CPU comparisons over 84 datasets** (72 original stress, six native, six focused). Raw host outputs and [comparison metrics](stress_root_cause/conventional_comparison.csv) are retained.

## Realistic ranges: no captured overflow, but cancellation remains possible

The six native Qwen KV replays have no unexpected NaN/Inf and relative L2 errors 8.26e-8–3.06e-7. They cover one captured shape/layer instance per precision/mode, not a complete inference distribution.

| Captured precision | Activation max absolute | Scale min … max |
|---|---:|---|
| W8 | 2.58619 | 0.000109553 … 0.001360893 |
| W4 | 2.59370 | -0.0216064 … 0.0185547 |
| W2 | 2.57643 | -0.172852 … -0.0281982 |

For K≤3072, |x|≤2.6, |w|≤128, |scale|≤0.173, sum(abs(x*w*scale))≤176,869; omitting scale gives ≤1,022,362. These bounds provide enormous overflow headroom, including before fragment scaling. They apply only while those bounds hold.

**Ordinary scalar ranges do not exclude severe relative cancellation.** Six focused Verilator cases replace each large/small pair by 1 and 2^-24, with row factors 1,-1,0.5,2. Activations stay within [-2,2]. Scales lie inside captured ranges: W8=2^-10, W4=2^-6, W2=-2^-3. Weights remain ±1/zero. These are deliberately correlated adversarial inputs, not native captures.

| Range-bounded case | Relative L2 | Maximum absolute error |
|---|---:|---:|
| W8 OFF | 1 | 1.52588e-5 |
| W4/W2 OFF | 0.96875 | 1.47820e-5 |
| W8 deferred G32 | 1 | 1.49012e-8 |
| W4 deferred G32 | 0.875 | 2.08616e-7 |
| W2 deferred G64 | 0.875 | 1.66893e-6 |

No new NaN/Inf occurred; all six RTL replays and operand checks passed. In scaled W8, previous=0.03125, delta=2^-22, scale=2^-10. Each FMA adds 2^-32, below half an upward ULP (2^-29); the residual disappears. Row-0 exact output is 2^-27 versus rounded zero; the largest row error is 2^-26. Conventional serial ADD/FMA also loses the residual. Small absolute error does not establish negligible downstream model impact.

## Production and publication decision

No RTL change is necessary under the specified **rounded arithmetic contract**. Saturating infinities, suppressing NaNs or increasing tolerances would change the arithmetic or hide failures. If the required contract instead guarantees exact-equivalent results, or finite output whenever the exact sum is finite, this architecture fails that stronger requirement; documentation would not fix it.

**Freeze recommendation: yes for optional approximate rounded RTL; no for accuracy-equivalence or universal LLM-safety claims.** Keep exact accumulation available. For the JSA paper:

- Report all NaNs, finite exact references, cancellation outliers and reduction-order dependence separately from RTL implementation correctness.
- State absolute and relative errors, nonfinite/finite-pair coverage and near-zero policy. Finite-only zero errors in NaN cases are not success.
- Disclose synthetic input restrictions and limited native coverage, including the range-bounded adversarial result.
- Suggested wording: “Rounded mode matched its specified ordered FP32 arithmetic in evaluated cases, but was not numerically equivalent to exact accumulation; overflow and ill-conditioned cancellation caused severe deviations.”
- Obtain representative layer/model and end-to-end quality evidence before claiming inference-quality preservation. This investigation establishes neither that claim nor a performance benefit.

## Reproduction and evidence

From this experiment directory, use the prepared Chipyard .conda-env Python:

1. python stress_root_cause/focused_ranges.py — only six new small cases; existing Verilator executables required.
2. python stress_root_cause/analyze_stress.py — saved-data analysis and CPU references.
3. python stress_root_cause/audit_root_cause.py — prior-evidence/RTL hash audit and new manifest.

Supporting files: first_nan_per_output.csv, arithmetic_traces.csv, subtotal_overflows.csv, case_metrics.csv, input_ranges.csv, conventional_comparison.csv, statistics.json, and per-case host commands/outputs, all under stress_root_cause/. New RTL evidence is isolated in runs/stress_root_cause/. Original reports, raw evidence, summaries and acceptance policy remain unchanged.

## Reference and archive clarification

The 72 original and six focused stress exact references were computed with the frozen Python arbitrary-precision oracle; no exact-RTL simulation was newly executed. The 120 main references elsewhere in the investigation were reused from older verification archives and confirmed byte-identical to their archived exact-RTL outputs. See EXACT_REFERENCE_PROVENANCE.md. The original 280 NaNs and all cancellation failures remain in the lossless archive index. The final README gives non-destructive extraction/analysis commands; historical audit manifests describe their original pre-finalization snapshot.
