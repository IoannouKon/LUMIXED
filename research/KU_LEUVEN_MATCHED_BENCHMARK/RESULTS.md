# Matched-cycle results

## Evidence and configurations

KU Leuven elaborated seven integer and four FP32 variants using its upstream Chisel cores. Its unmodified integer `TopTester` passed under Verilator. The independent integer smoke suite passed all 18 evaluations, including odd reduction length, partial output slabs, all-zero weights and signed extrema. The dyadic FP32 smoke suite passed all 12 evaluations using zero optional KU adder pipeline registers. LUMIXED elaborated compact and wide integer configurations and one compact exact-accumulation FP32 configuration. The production arithmetic and control RTL were used unchanged.

All 106 archived runs passed, covering 220,547 integer output words and 82,178 FP32 output words. Four KU FP32 outputs differed only in the sign bit of zero. Every other output matched the reference bit for bit. All 30 primary pairs met the acceptance criteria across the five shapes and both row counts.

| Design | Numerical path | Geometry | Native issue terms per cycle at R=1 / R=4 |
|---|---|---|---:|
| LUMIXED compact | INT8 × ternary → INT32 or exact dyadic FP32 | B8 / RF8 / YS2, ID8 | 8 / 16 |
| LUMIXED wide | INT8 × ternary → INT32 | B8 / RF4 / YS4, ID8 | 8 / 32 |
| KU 16 | INT8 × ternary → INT32 or dyadic FP32 | μ2, L2, J4, N slab 32 | 16 / 16 |
| KU 32 | INT8 × ternary → INT32 | μ2, L4, J4, N slab 32 | 32 / 32 |

The output criteria and timing boundary are defined in [BOUNDARY.md](BOUNDARY.md). Native residency and transport differ, so the ratios describe the measured work under each deterministic feeder. R=1 leaves LUMIXED's remaining row lanes unoccupied, while the KU geometry issues terms across K and N for one row at a time. A separate R=1 test at an 8-term KU point would control for active issue width.

## Projection cycles

Each cell gives **KU / LUMIXED** cycles. The complete [paired CSV](results/paired.csv) records utilization, phase counters and native traffic for every row.

| Path | R | Q | KV | O | Gate/Up | Down |
|---|---:|---:|---:|---:|---:|---:|
| INT8 KU 16 / Compact | 1 | 133,376 / 263,572 | 66,688 / 131,988 | 132,224 / 263,444 | 200,064 / 395,156 | 197,760 / 394,900 |
| INT8 KU 16 / Compact | 4 | 533,504 / 529,443 | 266,752 / 265,251 | 528,896 / 528,419 | 800,256 / 793,635 | 791,040 / 791,587 |
| INT8 KU 32 / Wide | 1 | 67,840 / 263,572 | 33,920 / 131,988 | 66,688 / 263,444 | 101,760 / 395,156 | 99,456 / 394,907 |
| INT8 KU 32 / Wide | 4 | 271,360 / 267,034 | 135,680 / 133,914 | 266,752 / 265,754 | 407,040 / 400,154 | 397,824 / 397,607 |
| Dyadic FP32 KU 16 / Compact | 1 | 133,312 / 263,956 | 66,656 / 132,372 | 132,192 / 264,212 | 199,968 / 395,540 | 197,728 / 396,052 |
| Dyadic FP32 KU 16 / Compact | 4 | 533,248 / 530,979 | 266,624 / 266,787 | 528,768 / 531,491 | 799,872 / 795,171 | 790,912 / 796,195 |

The weighted totals count 196 projection calls per row-group case using the synthetic 28-layer projection counts. The ratio is LUMIXED cycles divided by KU cycles.

| Path | R | KU cycles | LUMIXED cycles | Cycle ratio |
|---|---:|---:|---:|---:|
| INT8 KU 16 / Compact | 1 | 27,912,192 | 55,333,712 | 1.982421 |
| INT8 KU 16 / Compact | 4 | 111,648,768 | 111,082,188 | 0.994925 |
| INT8 KU 32 / Wide | 1 | 14,149,632 | 55,333,908 | 3.910625 |
| INT8 KU 32 / Wide | 4 | 56,598,528 | 55,958,868 | 0.988698 |
| Dyadic FP32 KU 16 / Compact | 1 | 27,901,440 | 55,441,232 | 1.987038 |
| Dyadic FP32 KU 16 / Compact | 4 | 111,605,760 | 111,512,268 | 0.999162 |

KU leads in every R=1 integer case. At R=4, compact LUMIXED leads in four of five shapes and trails KU 16 on Down by 547 cycles. Wide LUMIXED leads KU 32 on all five, with the smallest margin on Down. Its weighted R=4 cycles are 1.13% lower than KU 32 and 49.62% lower than LUMIXED compact. The compact pair differs by 0.51% in LUMIXED's favor. These modest cross-design margins depend on the modeled feeder, readout and matched nominal issue width.

The dyadic FP32 comparison uses 1.987 times as many weighted cycles on LUMIXED at R=1 and 0.08% fewer at R=4. KU's zero-register FP32 path needs separate routed frequency characterization.

## Phase and traffic interpretation

- **Table construction.** In LUMIXED the product table is built before selections for a resident activation slice. It can reuse those activation products across weight columns. KU builds four nonzero sign-pair representatives per two activations with an implicit zero. Its integer LUT outputs are registered. The serial KU row and slab schedule repeats work on the same activation rows across slabs. The counters record presented inputs and committed groups. Both datapaths can clock repeated values. Estimating switching activity requires a separate trace.
- **Weight reuse across R.** LUMIXED issues fewer external weight reads with more active row lanes. KU replays its native keys for each row and has no comparable DMA cache. For the balanced INT8 KV case at R=4, compact and wide LUMIXED respectively read 65,536 and 32,768 weight beats of eight bytes. KU presents four matrix copies' worth of scheduled keys, plus the startup/flush slots. The encoded density is two bits per logical weight in both implementations for μ=2 and W2. Presented KU port bytes and accepted LUMIXED DMA beats describe their native interfaces. A shared off-chip bandwidth or power claim requires a separate measurement.
- **Initialization and drain.** LUMIXED resets and configures one operation across all rows and columns. KU resets and drains each full-K row/slab, then the adapter reads one output per cycle. Its integer controller can carry the last registered enable into idle, so the verified adapter presents the neutral key during readout. A development harness omitted that neutral value, and the final runs replayed affected cases after recompiling the feeder. The readout schedule and all output comparisons are part of the archived evidence.
- **Use of parallel resources.** LUT issue utilization divides useful terms by native active peak and total resident-data cycles. R=1 utilization for LUMIXED is relative to eight reachable lanes. Reported rates must be paired with the physical configuration and cannot establish area efficiency. KU's integer native schedule commits every expected column group. Non-retiring cycles include startup and drain. LUMIXED's DMA and selection window overlaps active load and issue. Its window without selection is a controller observation and cannot isolate a particular reason for idleness.

For the smallest projection, **KV at R=4**, the independent counters show where time goes. LUMIXED phase counts include setup and its active controller residue separately. KU starts a core invocation per row and slab. An em dash marks a native metric without an equivalent.

| INT8 phase or metric | LUMIXED compact | LUMIXED wide | KU 16 | KU 32 |
|---|---:|---:|---:|---:|
| Total cycles | 265,251 | 133,914 | 266,752 | 135,680 |
| Reset/setup | 6 | 6 | 256 | 256 |
| Activation DMA load | 522 | 521 | &mdash; | &mdash; |
| Serialized LUT generation | 512 | 256 | &mdash; | &mdash; |
| Select with pipe / committed groups | 262,152 | 131,076 | 262,144 | 131,072 |
| Cycles without selection in union window | 0 | 0 | &mdash; | &mdash; |
| Controller residue / non-retiring core | 1 | 1 | 256 | 256 |
| Output store / collection cycles | 2,056 | 2,052 | 4,096 | 4,096 |
| DMA bus bytes / presented input bytes | 544,768 | 282,624 | 2,098,176 | 2,099,200 |

The [six-cycle TileLink sensitivity](results/int-latency6.csv) added 10 cycles at R=1 and 30 cycles at R=4 for every balanced compact INT8 projection. LUMIXED issued selection throughout the union window under both modeled service latencies. The [zero-heavy KV fixture](results/int-sensitivity.csv) used 83.3% zero weights and produced the same cycle counts as the corresponding balanced fixture. These tests hold response bandwidth constant and use deterministic arrivals. They do not model contention, interruptions, burst variation or sparse zero skipping.

In both integer R=4 pairs, KU's output collector accounts for 1,376,256 weighted cycles. As a sensitivity calculation, removing those KU collector cycles while keeping all LUMIXED costs changes the compact ratio from 0.99493 to 1.00734 and the wide ratio from 0.98870 to 1.01334. This asymmetric calculation shows that the reported R=4 lead fits inside the output-boundary effect. It cannot rank core-only throughput. Serialized LUMIXED table generation accounts for about 0.13% of its weighted resident cycles in both R=4 pairs.

For integer KV at R=4 the LUMIXED select-with-pipeline counters are 262,152 and 131,076 cycles for compact and wide. The respective KU committed-group counts are 262,144 and 131,072. They are close to the ideal issue counts for 16 and 32 terms per clock. They retain their native definitions, with pipeline cycles in the LUMIXED count. This supports an issue-width explanation for the matching R=4 cycle counts and provides a check against treating the resident-data ratio as a datapath advantage.

Across the integer runs, LUMIXED used 99.31–99.57% of its eight active terms per cycle at R=1 and 97.88–99.35% of its full active width at R=4. KU used 96.60–99.42% of its active width at both row counts. R=1 speed differences therefore persist even with high use of LUMIXED's reachable lanes.

## What can be claimed

The results support reference-verified resident-data comparisons and architectural trade-offs at the stated geometries. INT8 ternary covers the full signed activation range used by the fixture and a shared weight alphabet. The comparison exposes the difference between LUMIXED's row parallelism and reuse, and KU Leuven's within-row parallel LUT reuse. The FP32 corpus controls for addition order with exactly representable inputs and partial sums. The exact LUMIXED mode rounds once, while KU uses FP32 adder stages and rounded feedback. The dyadic result is specific to the tested corpus and the two stated arithmetic paths.

LUMIXED supplies native memory transactions and can reuse a physical weight beat across parallel rows. Its eight banks per row also cap active issue at eight terms on a single-row call in these configurations. KU's two-activation subset construction and parallel column selection expose a higher one-row issue width under a deterministic feeder. It specializes to the ternary domain and fixed reduction bounds. LUMIXED's runtime W8/W4/W2 flexibility and group-scaling variants lie outside this measured ternary comparison.

The shared memory and clock questions remain open. KU has exposed deterministic counter-driven ports and no input backpressure, while LUMIXED fetches through TileLink and accounts for output stores and acknowledgments. The KU 32-term INT8 and 16-term FP32 cases can demand 16 and 20 presented input bytes per scheduled clock respectively. LUMIXED accepts at most one 8-byte request beat per clock. KU's elaborated full reduction and 32-column state differ from LUMIXED's configurable run-time dimensions and larger storage provision. Raw FPGA area, maximum frequency, power, energy and board latency are therefore deferred. See the [common feeder proposal and U250 cases](FPGA.md).

Architecture details can be checked in the [KU Leuven pinned matmul and LUT sources](https://github.com/KULeuven-MICAS/ternary-lut-dse/tree/d88efb3eb2e80b254d9523f3766eb67207ab6c7a/src/main/scala/ternarylut) and [LUMIXED's pinned Chisel sources](https://github.com/IoannouKon/LUMIXED/tree/13c701bce0dc2e45fd0dba9877b65ab35b2beae8/src/main/scala). All measurements refer to [the archived runs](results/).
