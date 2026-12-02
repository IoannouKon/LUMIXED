# Group-scaling lane trade-off

## Scope and measurements

All 30 new Rocket simulations and independent ordered FP32 replay checks completed. All 30 full per-output fragment-operand multisets match the existing four-lane baseline. 30 outputs are byte-identical to baseline; 0 differ with changed retirement ordering. Unexpected NaN/Inf counts are 0/0. All outcomes remain in the data.

Only GROUP_SCALE_YS changes from 4 to 2 or 1. Constructor equality verifies every other parameter. B8/RF4/YS4/ID8, FP32 input/output, rounded accumulation, deferred scaling, R4, maximum K/N3072, 8-byte beats and two weight buffers remain fixed. Original firmware and activation/weight/scale bytes are reused verbatim. Runtime G remains 32 for W8/W4 and 64 for W2. Source/dependencies are frozen to publication revision 37476491457ee409fb7570ccdb93e7064c2d088b and its recorded generator/tool hashes.

All 15 four-lane results are reused; no four-lane simulations were repeated. PUBLICATION_TABLES.md gives the nine weighted comparisons. Maximum measured weighted overhead across precisions is -0.001% for two lanes and +73.760% for one lane. Per-projection/stage deltas retain both gains and regressions.

## Why sharing adds or hides cycles

The existing shared engine processes a four-row fragment in two batches with two lanes or four batches with one lane. Initialization clears all rows without using FMA lanes. The last batch can accept the next fragment and overlap synchronous scale lookup. Per-bank fragment FIFOs and their reserved credits are unchanged. Lower service rate can fill these queues, deassert canIssue, and backpressure the selection pipeline.

Some service cycles overlap DMA work. A final fragment and its output-memory update must drain before the K window changes, so not every extra scaling cycle can be hidden. The observer separately records selection issues, DMA-only stalls, group-credit-only stalls, simultaneous DMA/group blocking, group drain, other tail and other blocking. These mutually exclusive categories must sum exactly to the original combined-state counter. Observer state counts also match load/generation/combined/store counters in every run. DMA reservation statistics are scoped to the combined state.

A low canIssue signal while no input is needed is not labelled a causal credit stall. Engine-nonempty cycles may overlap useful work; they are not added to total. Bottleneck summaries retain joint blocking instead of double-counting it as two independent delays. Group drain specifically counts the completed-input tail while the engine or tagged write is pending.

Raw retirement timestamps independently quantify contribution rows, active retirement cycles, maximum rows committed per cycle and retirement span. They verify the batching service rate without treating activity as a physical power measurement. Direct bottleneck signals were not recorded for most four-lane archived runs; baseline-specific missing profiles are not fabricated.

## Arithmetic and numerical sensitivity

Independent host replay matches every observed FP32 FMA update and final output bit pattern. Separately, complete fragment-product multisets are compared for all 30 cases and one initialization per output is required. Initialization delta is verified zero; its scale sideband is ignored only because hardware explicitly bypasses FMA on that descriptor, including special-valued unused sidebands. Raw records are retained.

Queue/arbitration timing can permute fragments. FP32 FMA accumulation is non-associative, so identical mathematical fragment sums do not guarantee identical rounded outputs. numerical_accuracy.csv reports deviations from both the four-lane result and the exact reference. The exact bytes reuse Python mathematical references previously corroborated by archived exact RTL; no new exact campaign is run. These projection results do not replace the earlier numerical stress study or erase its 280 NaNs and cancellation failures.

## Structural resource potential

Generated RTL inspection verifies FP32 FMA instance counts 4, 2 and 1, alongside the actual converter instances. This is a structural 50%/75% reduction in FMA instance count, not measured LUT, DSP, power or area savings. Four output rows and their SRAM storage remain. Shared row selection, wider input multiplexing, batch control and forwarding logic also cost resources and can alter timing.

No production RTL was edited. This investigation exercises an existing generation-time option. No synthesis, placement, routing or Vivado installation/execution occurred.

## Recommendation

Evaluate the two-lane design first as the intermediate hardware candidate, retaining four lanes as the performance baseline. Use the measured per-precision overheads rather than a single pooled average: a memory-bound deployment may tolerate more sharing than a retirement-bound workload. One lane is a resource-constrained candidate only if its measured cycle cost is acceptable for the intended workload.

Whether either is worthwhile remains a hardware question. Compare all three under the same device, constraints, registered context, source revision and retention checks. Require measured resource/timing/power evidence before claiming area efficiency or energy improvement. These Rocket cycles use the original mm_magic_t functional memory without +dramsim; they are synthetic Qwen-shaped projections, not full inference, calibrated DDR results or verified FPGA frequency/throughput.
