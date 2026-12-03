# LUMIXED V1 release validation

Base: `13c701bce0dc2e45fd0dba9877b65ab35b2beae8`. Branch: `release/v1-validation`. No tag, merge, or research campaign.

The only production edit is an elaboration `require` in `SignExtractor.scala` rejecting XBitWidth=16 with MIN_INT_BITS=2. The original implementation fails with an undriven `io_out`; the release fails earlier with an explicit unsupported-activation message. Signed W2 weights, including −2, remain supported and tested.

## Executed checks

- Original issue reproduced and new explicit rejection verified (both expected nonzero exits).
- 12/12 fresh Verilator GEMMs PASS; 180/180 FP32 output elements match their intended references; assertions enabled and guards intact.
- Four elaborations: exact/rounded × OFF/deferred ON. Each simulator executes W8→W4→W2 with a single initial reset, so two consecutive precision changes are tested without resetting.
- Every GEMM: R=3, K=2081, N=5, B8/RF4/YS4/ID8; partial rows/columns, signed minima/maxima including −2, zero and mixed signs, multi-window operation and backpressure. Scaled W8/W4/W2 use G32/G64/G128 respectively.
- All four complete supported RTL closures match fresh pre-change elaborations after stripping only comments, source-location diagnostics and whitespace. No supported hardware change and no new Vivado routes.

Exact cases use arbitrary-precision sums, exact FP16 scaling when enabled, and a single final FP32 RNE. Rounded cases independently reconstruct every incoming subtotal/scale multiset and replay the actually observed retirement order using RNE FP32 addition (OFF) or true FP32 FMA (ON). Replay also checks initialization and final SRAM output. Rounded-to-exact differences are diagnostic, not failures. This small validation does not establish inference quality or broaden special-value guarantees.

| Mode | W | G | Cycles (test harness) | Reference mismatches | Matches to exact math / 15 |
|---|---:|---:|---:|---:|---:|
| OffExact | 8 | 0 | 26543 | 0 | 15 |
| OffExact | 4 | 0 | 8271 | 0 | 15 |
| OffExact | 2 | 0 | 7269 | 0 | 15 |
| OffRounded | 8 | 0 | 26584 | 0 | 6 |
| OffRounded | 4 | 0 | 8279 | 0 | 5 |
| OffRounded | 2 | 0 | 7275 | 0 | 3 |
| OnExact | 8 | 32 | 27481 | 0 | 15 |
| OnExact | 4 | 64 | 8387 | 0 | 15 |
| OnExact | 2 | 128 | 7331 | 0 | 15 |
| OnRounded | 8 | 32 | 27481 | 0 | 0 |
| OnRounded | 4 | 64 | 8387 | 0 | 3 |
| OnRounded | 2 | 128 | 7331 | 0 | 4 |

## PPA reuse and limitations

New routing is unnecessary because the release guard does not change any supported RTL. The archived full-core registered-context rounded designs are audited separately below. Exact modes retain their existing synthesis/historical PPA scope; this release does not promote older bare-core hold failures into a 50-MHz closure claim.

| Mode | Archived core match | Evidence scope |
|---|---|---|
| OffExact | PASS | Matched experimental synthesis RTL only; no matched full-core registered-context post-route archive asserted for exact mode. Older bare-core PPA retains its original hold/timing limitations. |
| OnExact | PASS | Matched experimental synthesis RTL only; no matched full-core registered-context post-route archive asserted for exact mode. Older bare-core PPA retains its original hold/timing limitations. |
| OffRounded | PASS | Matched full-core registered-context post-route U250 / Vivado2023.2 / 50MHz; reuse only on core identity PASS |
| OnRounded | PASS | Matched full-core registered-context post-route U250 / Vivado2023.2 / 50MHz; reuse only on core identity PASS |

OffRounded: archived setup slack 0.424 ns, hold slack 0.003 ns at 50 MHz; setup-derived estimate 51.083 MHz. Vectorless dynamic/total power 0.402/3.354 W. These are reused measurements, not new implementation runs.

OnRounded: archived setup slack 3.74 ns, hold slack 0.014 ns at 50 MHz; setup-derived estimate 61.501 MHz. Vectorless dynamic/total power 0.487/3.443 W. These are reused measurements, not new implementation runs.

## Reproduction

The original validation executed `run.sh`. The finalization repair runs only `finalize.py`; see `FINALIZATION.md` and `finalization_verification.json`. Run from the desired checkout:

```bash
bash verification/V1_RELEASE_VALIDATION/run.sh
LUMIXED_RELEASE_ROOT=/var/tmp/lumixed-v1-release-20261203 /home/kioannou/chipyard_1.13.0/.conda-env/bin/python -B verification/V1_RELEASE_VALIDATION/finalize.py
```

The prepared artifact root defaults to `/var/tmp/lumixed-v1-release-20261203`; set `LUMIXED_RELEASE_ROOT` to select it explicitly. Source and report paths derive from the checkout containing these scripts, independently of that artifact root. Finalization compares committed production RTL against the frozen base and requires a clean production tree; it does not require an uncommitted patch. See FINALIZATION.md for all required paths/dependencies and clean-checkout commands. Finalization audits/repackages prior measurements without running Verilator or Vivado. Use the recorded conda Python and classpath/tool hashes. `run.sh` uses that Python automatically. The documented command was executed on this host. The private Chipyard source copy is read-only during generation; all output is under the private cache. Compact original logs, replay summaries, vectors, traces, commands and hashes are included; compiled simulators/jars and larger generated RTL remain local.

`software/QWEN_VERIFY/run_qwen_verify.py` still references obsolete `Linear-sw.c` (for example lines 285/536). It and old staged Chipyard/pre-refactor QWEN runners remain historical evidence. They are not the release-validation command. Existing research branches and archives are unchanged. The production arithmetic contract and its published retirement-order/overflow/rounding limitations are preserved.

No V1 tag is created. No research branch is merged.
