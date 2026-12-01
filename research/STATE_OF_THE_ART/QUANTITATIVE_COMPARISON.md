# Quantitative comparison

**The clearest existing advantage is low DSP use with FP32 activations and three signed weight precisions.** LUMIXED's best W8 cycle result is slower than either edited Gemmini array. The archives do not establish a throughput or workload-energy win over a published LUT accelerator.

## Measured cycles and work

The original stage CSVs contain five measured Verilator GEMMs per configuration and precision, at R=4. The weighted sum is 28×Q + 56×KV + 28×O + 56×Gate/Up + 28×Down. It represents 196 synthetic projection calls and 1,761,607,680 logical MACs. Controller-active cycles include stalls. The reported load-W-and-select phase overlaps W loading and arithmetic, so its two component counters must not be summed. This is a projection estimate built from measurements. [Stage evidence and method](../../verification/README.md) · [Extracted exact values and operation rates](tables/performance.csv)

| Geometry | OFF W8 | OFF W4 | OFF W2 | ON W8 | ON W4 | ON W2 |
|---|---:|---:|---:|---:|---:|---:|
| B4/RF4/YS4 | 469.85 | 112.96 | 112.53 | 461.85 | 119.30 | 115.71 |
| B8/RF4/YS4 | **298.51** | **68.08** | **57.38** | **305.29** | **74.79** | **60.57** |
| B8/RF8/YS2 | 356.19 | 117.21 | 112.58 | 356.71 | 123.11 | 115.73 |
| B16/RF4/YS2 | 316.36 | 108.76 | 58.88 | 335.08 | 115.19 | 62.11 |

ID8 exact-mode weighted projection cycles, millions. B8/RF4/YS4 unscaled uses 5.90, 25.87 and 30.70 logical MACs per active cycle at W8/W4/W2 respectively. The overlapped load/select phase contributes approximately 98.27%, 96.15% and 95.94%. Its W4/W2 cycle reductions against its W8 are 4.38× and 5.20× on these workloads. Distinguish matched same-precision geometry comparisons from same-design precision sensitivity. W2 gains little over W4 in two geometries. G32 for W8/W4 and G64 for W2 are the archived scaled settings. Scale ON/OFF changes range from −1.70% to +9.84% in the ID8 exact comparison. A negative observed delta warrants schedule analysis. ID16 improves some cases and regresses others. B8/RF8/YS2 OFF W8 increases from 356,193,348 to 439,802,356 cycles. Same-design B8/RF4/YS4 OFF W2 is slightly faster at ID16 (57,114,736 cycles), a distinct DSE point. [Scaling deltas](tables/scaling_overhead.csv) · [Exact-mode cycle figure](figures/exact_projection_cycles.svg)

![Exact active projection cycles by precision, scale mode and geometry](figures/exact_projection_cycles.svg)

## Rounded routing results

| Geometry | Scaling | LUT | FF | DSP | BRAM36/18 | URAM | Dynamic / static / total W | WNS / WHS ns | Setup-derived MHz |
|---|---|---:|---:|---:|---:|---:|---|---|---:|
| 4/4/4 | OFF | 63,748 | 8,280 | 0 | 70 / 1 | 0 | 0.228 / 2.949 / 3.177 | 1.357 / 0.010 | 53.639 |
| 8/4/4 | OFF | 123,277 | 12,266 | 0 | 110 / 1 | 0 | 0.402 / 2.953 / 3.354 | 0.424 / 0.003 | 51.083 |
| 8/8/2 | OFF | 60,955 | 8,351 | 0 | 70 / 1 | 0 | 0.182 / 2.948 / 3.131 | 0.851 / 0.010 | 52.222 |
| 16/4/2 | OFF | 127,556 | 12,480 | 0 | 118 / 1 | 0 | 0.383 / 2.952 / 3.335 | 0.038 / 0.010 | 50.095 |
| 4/4/4 | ON | 80,151 | 14,534 | 10 | 199 / 1 | 0 | 0.344 / 2.952 / 3.296 | 4.313 / 0.010 | 63.747 |
| 8/4/4 | ON | 158,429 | 23,289 | 10 | 239 / 1 | 0 | 0.487 / 2.955 / 3.443 | 3.740 / 0.014 | 61.501 |
| 8/8/2 | ON | 78,794 | 14,099 | 6 | 199 / 1 | 0 | 0.333 / 2.952 / 3.285 | 3.741 / 0.004 | 61.504 |
| 16/4/2 | ON | 159,635 | 22,935 | 6 | 247 / 1 | 0 | 0.444 / 2.954 / 3.398 | 4.452 / 0.012 | 64.317 |

All eight routed at 50 MHz on AMD U250 xcu250-figd2104-2-e with Vivado 2023.2 and passed setup and hold for their observable registered wrapper. Values were checked against raw utilization, timing and power reports, with archive members recorded per row. Power is vectorless at 50 MHz, Medium confidence, including device static. Setup estimates use 1000/(20−WNS) and describe the evaluated constraint. The ON wrapper additionally implements scale commands and bounds random N in its traffic generator. Changes in wrapped power include those traffic and wrapper differences. At B8/RF8/YS2, ON adds 17,839 LUTs, 5,748 FFs, 129 BRAM36 and six DSPs, while dynamic estimate rises from 0.182 W to 0.333 W. Internal and wrapper costs need hierarchy-aware comparison. [Resources](tables/hardware_resources.csv) · [Power](tables/power_and_energy.csv) · [Rounded resource–power figure](figures/rounded_resource_power.svg)

The resource–power figure shows a two-variable frontier **within each scaling mode**. B8/RF8/YS2 minimizes both plotted variables among these points. This finding does not account for cycles, FFs or timing slack. A performance–area frontier needs matched rounded GEMM cycles or exact-mode timing-clean PPA on the same source configuration. The split evidence suggests two candidates for the eventual frontier, B8/RF8/YS2 for resource efficiency and B8/RF4/YS4 for latency.

![Routed LUMIXED resource and estimated power frontier](figures/rounded_resource_power.svg)

## Edited Gemmini

| Design | W8 active projection cycles | W8 invocation cycles | LUT | FF | DSP | BRAM36/18 | Dynamic / static / total W | WNS / WHS ns |
|---|---:|---:|---:|---:|---:|---|---|---|
| 4×4 | 163,439,752 | 163,487,884 | 54,494 | 26,464 | 169 | 0 / 64 | 0.209 / 2.948 / 3.157 | −0.051 / −2.325 |
| 8×8 | 80,097,024 | 80,147,088 | 130,038 | 46,210 | 224 | 0 / 0 | 0.277 / 2.949 / 3.227 | +0.243 / −2.548 |

The left columns are ID16 sim cycles and the right columns ID8 routed estimates/counts. Both Gemmini ID8 PPA results have global hold violations. The 4×4 also misses setup at 50 MHz. Internal setup estimates in the CSV are diagnostic. At unscaled W8, best ID8 LUMIXED takes 1.83× and 3.73× the active cycles of Gemmini 4×4 and 8×8 respectively. Even the closest ID16 LUMIXED result (B8/RF4/YS4) takes about 3.73× the Gemmini 8×8 active cycles. Same W8 inputs and shapes improve the comparison. The accumulators, DMA pools, transactions and timing boundaries differ. At W4 and W2 the best unscaled LUMIXED uses 15.0% and 28.4% fewer cycles than Gemmini 8×8 W8. This is a comparison across precision modes with no quality-equivalence claim. [Gemmini cycle archive](../../verification/GEMMINI_EDITED_QWEN_W8/README.md) · [Gemmini routing archive](../../Hardware_Estimation/Gemmini_Baseline_ID8/README.md)

Compared with the routed Gemmini 8×8 count, B8/RF8/YS2 OFF records 53.1% fewer LUTs and 81.9% fewer FFs, zero versus 224 DSPs and 70 BRAM36 + one BRAM18 versus none. Gemmini 4×4 uses fewer LUTs than every rounded LUMIXED geometry. At B8/RF4/YS4 and B16/RF4/YS2 the unscaled vectorless power estimate is higher than both Gemmini values. The different wrappers and failed Gemmini timing qualify all PPA comparisons. BRAM count is a significant LUMIXED cost, particularly with scaling. A single metric cannot rank the whole resource vector. [Audited hardware and power](tables/hardware_resources.csv)

Gemmini internal WNS/WHS are −0.051/+0.002 ns for 4×4 and +0.243/+0.009 ns for 8×8. Both overall hold failures come from external paths under zero-delay I/O assumptions. A timing-clean registered replay is needed to interpret routed results at a common operating clock. [Gemmini boundary diagnosis](../../Hardware_Estimation/Gemmini_Baseline_ID8/README.md)

## Provenance and numerical limits

| Evidence | Identity | Defensible use |
|---|---|---|
| Current standalone RTL | 13c701bce0dc2e45fd0dba9877b65ab35b2beae8 | Architectural description |
| Exact ON and OFF cycles | 9673f0bfa3335c47e5055bcfec0a7ea4ba5a464d, same source manifest and JAR SHA in both archives | Exact-mode cycles, scaling costs and 240 passes with 1,572,864 matched FP32 values |
| Rounded OFF U250 | c1d7d78e43f8d46fd08f0ad29afcbe26eb1ca2f9 | Routing and 48-smoke campaign for that build |
| Rounded ON U250 | a6c24594e8198d00558e76a66256ac9cecf23bf1 | Routing and 48-smoke campaign. All 13 listed Scala source hashes match the frozen standalone Git blobs. |
| Edited Gemmini | Archived Chipyard/Gemmini hashes and patch for ID16 sim, separate ID8 hardware source manifest | Partial W8 comparison and implementation resource context |

The full exact projection matrix and rounded directed smoke suites differ in workload and RTL provenance. The local rounded numerical workstream also archived 11 completed supplemental Rocket runs, all unscaled at ID8. Each matches the earlier exact run in shape, operand hashes and expected-reference hash. The benchmark counter markers are the same. Every compared total differs, with signed differences from about −3.21% to +3.98%. Table-generation counts agree in all 11. B8/RF4/YS4 W8 covers all five shapes and aggregates to 293,939,296 rounded cycles versus 298,512,872 exact cycles (−1.53%). W4 and the second geometry are incomplete; the cross-check includes no W2 or scaling-ON runs. This is a cross-revision comparison and cannot isolate the effect of rounding. It establishes that published exact totals cannot serve as rounded totals for the observed builds. [Rounded subset and raw counter excerpts](sources/rounded_soc_cycle_subset.csv)

The numerical workstream's larger rounded matrix uses a six-cycle ordered TileLink responder without Rocket, a different timing environment. For physical throughput/LUT or an area–performance frontier, either rerun the needed rounded cases in the fixed Rocket harness or align the cycle environment with the measured implementation and report its boundary. To isolate arithmetic mode, compare exact and rounded elaborations on one common source revision with the same input bits, scale settings, memory model, counters and build manifest. No new numerical evaluation was run for this investigation. [Audit output](sources/archive_audit.json) · [Source index](sources/SOURCE_INDEX.md)
