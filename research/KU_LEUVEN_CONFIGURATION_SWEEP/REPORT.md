# KU Leuven configuration sweep

Accepted 50/50 Qwen-shaped projection cases; failures: 0. Upstream arithmetic unchanged. No Vivado.

## Weighted 196-projection cycles

| Configuration | R | Terms nominal/active | Cycles | Computational utilization |
|---|---:|---:|---:|---:|
| ku2 | 1 | 16/16 | 27,912,192 | 98.613% |
| ku2 | 4 | 16/16 | 111,648,768 | 98.613% |
| ku4 | 1 | 32/32 | 14,149,632 | 97.264% |
| ku4 | 4 | 32/32 | 56,598,528 | 97.264% |
| lumixed-compact-1 | 1 | 16/8 | 55,333,712 | 99.488% |
| lumixed-compact-1 | 4 | 16/16 | 111,082,188 | 99.116% |
| lumixed-wide-1 | 1 | 32/8 | 55,333,908 | 99.487% |
| lumixed-wide-1 | 4 | 32/32 | 55,958,868 | 98.376% |
| lumixed-compactr1-1 | 1 | 16/16 | 27,772,752 | 99.108% |
| lumixed-compactr1-1 | 4 | 16/16 | 111,085,716 | 99.113% |
| lumixed-wider1-1 | 1 | 32/32 | 14,335,944 | 96.000% |
| lumixed-wider1-1 | 4 | 32/32 | 57,338,484 | 96.009% |
| mu2-L4-J2 | 1 | 16/16 | 27,912,192 | 98.613% |
| mu2-L4-J2 | 4 | 16/16 | 111,648,768 | 98.613% |
| mu4-L2-J2 | 1 | 16/16 | 27,912,192 | 98.613% |
| mu4-L2-J2 | 4 | 16/16 | 111,648,768 | 98.613% |
| mu4-L1-J4 | 1 | 16/16 | 27,912,192 | 98.613% |
| mu4-L1-J4 | 4 | 16/16 | 111,648,768 | 98.613% |
| mu4-L4-J2 | 1 | 32/32 | 14,149,632 | 97.264% |
| mu4-L4-J2 | 4 | 32/32 | 56,598,528 | 97.264% |
| mu4-L2-J4 | 1 | 32/32 | 14,149,632 | 97.264% |
| mu4-L2-J4 | 4 | 32/32 | 56,598,528 | 97.264% |

## Objective selection for subsequent hardware evaluation

Rank all verified KU configurations, including archived baselines, by minimum weighted cycles within each 16/32-term class and R. Preserve all exact ties; no selection based on LUMIXED advantage. These are native cycles, not measured throughput at achieved clock frequency.
- R=1, 16 terms: ku2, mu2-L4-J2, mu4-L2-J2, mu4-L1-J4, 27,912,192 cycles.
- R=1, 32 terms: ku4, mu4-L4-J2, mu4-L2-J4, 14,149,632 cycles.
- R=4, 16 terms: ku2, mu2-L4-J2, mu4-L2-J2, mu4-L1-J4, 111,648,768 cycles.
- R=4, 32 terms: ku4, mu4-L4-J2, mu4-L2-J4, 56,598,528 cycles.

Recommend evaluating the full cycle-optimal tie set, including existing baselines. If resources limit the later Vivado campaign, use LUT table-entry counts and feeder bit widths as explicit structural tie-break candidates, not as measured area or timing. mu4 stores 40 combinations per table versus 4 for mu2; increasing mu does not automatically improve matched-term cycle performance.

## Numerical and adapter validation

The feeder uses unchanged counter/start/done/readout scheduling, with mu-dependent activation strides, seven-bit mu4 keys and four-bit mu2 keys. Keys follow pinned upstream MatmulUtil: radix-three digits (1-w), mirrored around 4/40, plus sign bit. Full decode round-trip and exact scalar dot checks cover every 9/81 key pattern. Separate HDL tests exercise exhaustive patterns, signed INT8 extremes, zeros and odd-K/partial-column tails. Four mu2 KV cross-checks require identical complete baseline timing/traffic counters and output hashes. No arithmetic RTL changes or hand-patched generated RTL.

All accepted outputs match the independent exact int64 matrix product bit-for-bit as INT32. Full outputs, inputs, keys, generated RTL, logs and executable hashes remain local. Per-case input/weight/reference/output hashes match archived peers. Tolerances are fixed at zero.

## Bottlenecks and comparison limits

Core cycles include registered LUT startup/drain; retirement cycles identify enabled column-group updates. Total includes per-row/per-column-tile reset and explicit one-word-per-cycle output collection. `bottleneck_summary.csv` separates reset, nonretiring core and readout cycles; presents activation/key traffic and structural LUT counts. The model uses resident inputs; it measures no external-memory DMA stalls for KU. Native interface comparisons retain the established boundary limitations in the parent benchmark. Equal nominal parallelism is separately reported from effective R=1 LUMIXED activity (8 active lanes in the old multi-row configurations). No measured hardware PPA claims.

Only mu/L/J and benchmark-only packing change for KU; physical output tile32, dependencies and operands are preserved. No new LUMIXED simulations, performance tuning or upstream arithmetic changes. Failed attempts are retained in failures.json and excluded from speedup claims; successful publication requires all source-supported cases and adapter checks to validate.
