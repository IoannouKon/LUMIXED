# ID16 publication evaluation

## Measured result

All 60 ID16 Rocket cases completed with zero observed-arithmetic replay mismatches. Against frozen ID8 results, 40 projections improve, 20 regress and 0 are identical. These classifications compare integer cycle totals; no post-hoc numerical or performance tolerance is applied.

Largest cycle reduction: B8_RF4_YS4_ID16_scaled_W4_GATE_UP, +8.493%.
Largest regression: B8_RF8_YS2_ID16_unscaled_W8_Q, -30.936%.
PUBLICATION_TABLES.md gives all 12 weighted results; id8_vs_id16_projection_cycles.csv includes every stage of every projection.

## Method and isolation

Source is frozen at 37476491457ee409fb7570ccdb93e7064c2d088b. Four Scala overrides change only Dma_Ids from 8 to 16. Constructor equality is independently checked. FP32 activation/output, rounded accumulation, full-YS deferred scaling or OFF, R4, maximum K/N3072, 8-byte beats and two weight buffers remain unchanged. W8/W4/W2 use the original ID8 operands, scales, group sizes and ELF binaries. No firmware is recompiled. Scaled group sizes remain G32 for W8/W4 and G64 for W2; unscaled G is zero.

Memory remains mm_magic_t in the original Rocket test harness, with +loadmem and without +dramsim. Total equals load_x + generate_brams + load_w_and_select + store_o. Load-W and selection overlap; never add them independently. This memory model is not calibrated board DDR.

Unavoidable differences are DMA-derived storage/source widths and interconnect elaboration, configuration/model names, build paths and passive DMA instrumentation. No production RTL was edited. Source, classpath, compiler, runtime and model provenance are included. Seven common runtime objects match byte-for-byte; the three memory objects differ only in embedded generated-source path strings. All their instruction sections are identical and every allocated code/data section matches after normalizing those known paths (12 object comparisons across four builds).

## DMA observations

The observer samples the actual accelerator clock. Its state counts must match the hardware counters. The combined state is partitioned into issue, weight-buffer waiting, tail and other blocking. dma_weight_buffer_wait_cycles counts READ_ON, column<N and selected buffer not ready in the combined state. Other blocking can include group-engine readiness.

load_w measures DMA activity, not pure waiting. ID8 pure waiting was not recorded for most cases; unavailable cells are explicitly blank. One directly measured ID8 full-Q trace is reused. ID16 waiting and occupancy are directly observed in all 60 cases.

Reserved IDs include returned responses buffered for ordered delivery. peak_unreturned_requests subtracts buffered responses; reserved occupancy alone is not network concurrency. Auxiliary occupancy samples include initialization/drain states as well as counter-active states; state_cycles preserves that boundary. Main totals retain the original PC boundary.

Additional capacity does not guarantee improvement. Examine matched total/stage deltas together with >8 occupancy, full-ID, request-backpressure and response-buffer measurements. A case rarely using more than eight IDs has limited exposure to extra capacity. Using more IDs while regressing demonstrates coupled request/response timing, ordered retirement, prefetch buffering and interconnect scheduling. These profiles localize stalls but do not identify a unique internal arbiter as the cause.

## Where ID16 helps and where it does not

B8/RF4/YS4 W4 improves weighted cycles by 3.802% without scaling and 6.312% with scaling. The combined load/select stage falls by 2,576,980 and 3,496,556 cycles respectively. Its W8 results change little: -0.069% and +0.429%.

B8/RF8/YS2 W8 regresses: weighted cycle reductions are -23.976% and -20.432%. Combined-stage time increases by 85,147,440 and 75,522,188 cycles. These unfavorable results are retained. The geometry also shows mixed W4 per-projection effects, with weighted reductions -1.406% / -0.639%.

All ID16 W2 cases have zero weight-buffer waiting. Their generation and combined-stage counts match ID8; modest total improvements arise from activation/scale preload and output storage. Generation counts match ID8 throughout the entire sweep. load_x includes the initial group-scale preload when scaling is ON.

The reservation profiles show whether the larger capacity is exercised, but do not prove an intrinsic bandwidth gain. Keep the mixed outcomes and the Rocket memory context explicit in the paper. New ID16 PPA and an appropriate target-memory evaluation are still required before selecting ID16 as a physical design improvement.

## Numerical validity

50/60 outputs are byte-identical to ID8; 10 differ. For each changed case, complete per-output fragment-operand multisets are compared after verifying/normalizing only zero-delta finite-scale initialization sidebands. Independent ordered FP32 ADD/FMA replay must match every RTL update and final output bit pattern. Same fragments retiring in different orders can give different rounded results; ordered arithmetic correctness is distinct from equality to exact accumulation.

Exact mathematical reference bytes reuse original Python references corroborated by archived exact RTL outputs. No new exact campaign is run. numerical_accuracy.csv reports deviation against both exact and ID8 rounded outputs. All unfavorable results are retained. The earlier 280 stress NaNs and cancellation failures remain part of the separate accuracy archive.

## Vivado status and limits

Four ID16 standalone cores and registered contexts are prepared; Vivado was not launched. Manifests specify xcu250-figd2104-2-e, 20ns, matched context logic, and necessary four-bit source-ID/16-bit in-flight tracking. No ID16 LUT/DSP/power/timing measurements are claimed. Cycle reductions do not establish FPGA throughput or energy gains until matching ID16 PPA exists.

These are synthetic Qwen-shaped projections, not full inference or equal-quality model benchmarks. Historical cross-build exact-versus-rounded speedups remain invalid causal comparisons; this study changes DMA capacity while preserving firmware and the frozen rounded implementation.
