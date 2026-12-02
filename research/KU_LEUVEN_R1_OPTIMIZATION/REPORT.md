# KU Leuven matched benchmark: R=1 redistribution

Validated 30/30 new cases; 0 failures; 0 bit mismatches.

Unchanged production RTL, ternary operands, native host driver, deterministic memory latency 1, ID8 and numerical reference. Scaling and rounded accumulation OFF. Parent matched benchmark commit `2b59d00`. No Vivado.

| Configuration | Format | R | New cycles (196 projections) | Old cycles | KU cycles | Speedup vs old | Speedup vs KU |
|---|---|---:|---:|---:|---:|---:|---:|
| compactr1 | int | 1 | 27,772,752 | 55,333,712 | 27,912,192 | 1.9924 | 1.0050 |
| compactr1 | int | 4 | 111,085,716 | 111,082,188 | 111,648,768 | 1.0000 | 1.0051 |
| wider1 | int | 1 | 14,335,944 | 55,333,908 | 14,149,632 | 3.8598 | 0.9870 |
| wider1 | int | 4 | 57,338,484 | 55,958,868 | 56,598,528 | 0.9759 | 0.9871 |
| compactr1 | fp32 | 1 | 27,880,272 | 55,441,232 | 27,901,440 | 1.9885 | 1.0008 |
| compactr1 | fp32 | 4 | 111,515,796 | 111,512,268 | 111,605,760 | 1.0000 | 1.0008 |

## Bottleneck analysis

Redistribution preserves physical B×YS lanes but changes banking and product-table construction. At R=1 all 16 or 32 lanes are active, versus 8 previously. At R=4 the new hardware serializes activation rows; resident cycle improvements are not guaranteed. Compare measured stage deltas rather than peak parallelism alone.

`comparison.csv` exposes load-X, table generation, selection/accumulation, combined weight/selection window, storage and DMA traffic. `window_without_selection` includes pipeline/tail/controller effects and is not an exclusive DMA-stall counter. Weight-load and selection overlap; do not add overlapping counters. No claim about causal DMA stalls beyond available instrumentation.

- compactr1 int R=1: generation 35,840; selection 27,525,904; combined window 27,525,904; nonselection window 0; load-X 36,428; storage 172,816 cycles (196 projections).
- compactr1 int R=4: generation 143,360; selection 110,103,616; combined window 110,103,616; nonselection window 0; load-X 145,712; storage 691,264 cycles (196 projections).
- wider1 int R=1: generation 17,920; selection 14,107,016; combined window 14,107,016; nonselection window 0; load-X 36,428; storage 172,816 cycles (196 projections).
- wider1 int R=4: generation 71,680; selection 56,428,064; combined window 56,428,064; nonselection window 0; load-X 145,712; storage 691,264 cycles (196 projections).
- compactr1 fp32 R=1: generation 35,840; selection 27,525,904; combined window 27,525,904; nonselection window 0; load-X 143,948; storage 172,816 cycles (196 projections).
- compactr1 fp32 R=4: generation 143,360; selection 110,103,616; combined window 110,103,616; nonselection window 0; load-X 575,792; storage 691,264 cycles (196 projections).

## Validation and limitations

All output elements are saved locally. Independent NumPy int64 matmul establishes exact INT32 references. The matched FP32 operands are integers scaled by 2^-8; every intermediate is exactly representable. Complete FP32/INT32 output bit patterns are checked, including signed zero. Input/ternary/reference hashes must equal the corresponding frozen baseline, and unchanged driver/source/dependency hashes are checked before building.

Native-interface resident cycles are not end-to-end software/Rocket inference performance. KU and LUMIXED retain their documented native data interfaces. No measured area, timing, power or DSP savings are implied. R=4 serialization and wide-bank generation cost may offset R=1 gains. Unfavorable outcomes remain included.

Large RTL, compiled simulators, fixtures, raw outputs and logs remain under the local build directory; compact source/manifests/CSVs/plots are under this branch. See README.md and source_manifest.json.
