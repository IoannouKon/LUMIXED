# LUMIXED V1 architecture

[Project overview](../README.md) · [Setup](setup.md) · [Software API](../software/tests/README.md#buffers-and-api)

LUMIXED computes `X[R,K] × W[K,N] → O[R,N]`. It stores scalar activation products
and reuses them across output columns. The implementation is a Chisel generator;
the host configures each invocation through RoCC, and TileLink DMA transfers the
operands and outputs. The [main README](../README.md#architecture-at-a-glance)
shows the system, banked datapath, and window-reuse diagrams.

This guide describes the checked-in RTL. A feature being present in the generator
does not imply that every parameter combination has been experimentally validated.
The [research index](research-index.md) identifies measured configurations.

## Parameters and notation

| Symbol | Meaning |
|---|---|
| `R`, `K`, `N` | Invocation dimensions, within the generated capacities `Rin`, `Cin`, `Cout` |
| `B` | Banks operating in parallel over K, per active row |
| `YS` | Parallel activation rows; decoded weights are shared across them |
| `RF` | Product-table capacity factor |
| `w` | Runtime signed weight width: 8, 4, or 2 bits |
| `L` | Resident activation positions per bank in the current window |
| `Gq` | Quantization group size: 32, 64, or 128 K terms |
| `ID` | Configured shared DMA source-slot capacity |

**The supplied diagrams use `G` for `L`.** The software API instead uses `G` or
`GROUP_SIZE` for the quantization group size (`Gq` here). Those are different
quantities. `LUT` in a datapath diagram means SRAM holding products; FPGA
utilization reports also use “LUT” for a different physical resource.

## Product generation and reconstruction

For each resident activation, [Product_Generator.scala](../src/main/scala/Product_Generator.scala)
builds even-magnitude products. A signed weight selects an entry using its
magnitude. Even weights use the selected product directly; odd magnitudes select
the next even product and subtract one signed activation contribution. For finite
activations, zero weights contribute zero. Weight and activation signs determine the product sign,
including the most negative signed W2 value, `−2`.

The floating-point path performs this operation on the activation's **integer
significand**, retaining sign/exponent metadata. It then aligns the selected
integer product into a wide fixed-point representation. Thus the product table
does not contain independently rounded FP32 multiplication results. Integer
paths use their own chunk/sign-extension logic and packing constraints.

![Activation placement across banks and table positions, followed by weight decoding, even-product lookup and finite-floating-point reconstruction.](assets/lumixed-product-reconstruction.png)

*Scheduling and finite-FP reconstruction. In this figure, `G` means resident
positions per bank. The alignment `e` is a decoded nonnegative shift: exponent
field minus one for normal values, and zero for subnormals. It is not the raw
IEEE exponent field or the unbiased exponent. NaN/Inf flags travel separately
and are omitted from this finite-value illustration.*
[Full-size image](assets/lumixed-product-reconstruction.png) · [SVG](assets/lumixed-product-reconstruction.svg)

See [FP16.scala](../src/main/scala/FP16.scala) for FP16/FP32 decoding and final
conversion, [SignExtractor.scala](../src/main/scala/SignExtractor.scala) for
activation chunking, and the selection pipeline in
[LUMIXED_Top.scala](../src/main/scala/LUMIXED_Top.scala) for reconstruction.

## Capacity and scheduling

For the standard FP build (`WBitWidth=8`, `minWeightBits=2`), product storage has
`RF × 64` entries per bank. A resident activation needs `2^(w−2)` entries, so:

```text
L_max = RF × 2^(8 − w)
```

At RF4, the maxima are 4, 64, and 256 activation positions per bank for W8, W4,
and W2. These are storage limits. The actual window is bounded by the remaining
K terms and the selected scheduling/scaling mode; short matrices and tails do
not fill every bank.

The controller loads an activation window, generates its product tables, and
visits all N output columns before replacing that window. Weight decoding is
shared across YS rows. `B × YS` is the physical product-lane count when rows and
banks are fully occupied; it is not a sustained MAC/cycle guarantee. A single
active row cannot use the inactive rows of a fixed-bank build automatically.

Two weight buffers allow DMA filling and selection to overlap. Selection starts
when its buffer is ready and downstream queues have credit. After the last K
window, the controller drains computation for every column before output DMA
begins for the active row group. The [window-reuse figure](assets/lumixed-window-reuse.png)
illustrates column 0 and the intervening column sweep; its B3/YS2 geometry is
explanatory rather than a reported implementation point.

Lower precision therefore changes both weight bytes and activation residency.
It can change the number of window visits and associated memory/scheduling work;
packed-byte ratios alone are not a performance model.

## Accumulation and output storage

![Unscaled LUMIXED datapath with product generation, double-buffered weights, bank reduction and SRAM-backed output accumulation.](assets/lumixed-unscaled-datapath.png)

*Unscaled dense datapath with fixed grouping and full-row utilization. Scaled
builds use group fragments and scale processing before final output accumulation,
so this reduction path does not describe every build. The `B × YS` label denotes
physical lanes, and the diagram's `G` denotes resident positions per bank.*
[Full-size image](assets/lumixed-unscaled-datapath.png) · [SVG](assets/lumixed-unscaled-datapath.svg)

**Exact floating-point accumulation** retains the wide representation through
summation and, when enabled, exact scale multiplication. Conversion to FP32
rounds once at the final output using round-to-nearest, ties-to-even. “Exact”
describes this supported arithmetic contract; it does not promise equality with
a software GEMM that rounds after each multiply/add or uses a different order.

**Rounded accumulation** is an FP32-only build option. Unscaled execution rounds
subtotals before FP32 addition. Scaled execution rounds bank fragments, widens
FP16 scales exactly, then uses FP32 fused multiply-add updates. Retirement order
is part of this contract. Cancellation and intermediate overflow can produce
large differences from an exact sum; a passing tolerance check is distinct from
bit-exact replay of that order. See the [numerical campaign](https://github.com/IoannouKon/LUMIXED/blob/3070f34481f0bc792a62cdf9cbdd71f9bfcd91bd/verification/ROUNDED_NUMERICAL_ACCURACY/REPORT.md).

[OutputAccumulator.scala](../src/main/scala/OutputAccumulator.scala) owns output
state and its update path. Partial sums remain in SRAM across K windows. Output
packing and a queue feed DMA; completion waits for accepted writes and responses
to drain.

## Deferred and aligned group scaling

Group-scaled execution requires finite activations and finite FP16 scales.
Scales have layout `[ceil(K/Gq)][N]`. **Aligned scaling**
restricts activation windows to group boundaries. **Deferred scaling** preserves
larger windows and sends group-tagged bank fragments to
[GroupScaleEngine.scala](../src/main/scala/GroupScaleEngine.scala).

`GROUP_SCALE_YS` selects the number of physical scaling lanes. Queues and credits
prevent selection from overwriting pending fragments. Fewer scaling lanes can
therefore create backpressure; performance depends on fragment arrival rate as
well as the number of arithmetic lanes. The completed [scaling-lane campaign](https://github.com/IoannouKon/LUMIXED/blob/8d8616fd75802c56aaa75e881b008b1ac00e19bc/verification/GROUP_SCALE_LANE_EVALUATION/REPORT.md)
records that sensitivity. The product-table design avoids a general activation–
weight multiplier in each selection lane, but scaling still uses multiplication
or FMA hardware; this is not a blanket claim that every configuration is DSP-free.

## DMA and counter boundaries

[DMA.scala](../src/main/scala/DMA.scala) manages source slots, accepted requests,
and responses. A reserved source ID or a buffered response is not necessarily a
transaction currently outstanding on TileLink. Increasing `Dma_Ids` alone does
not guarantee faster execution; readiness, backpressure, and response ordering
also matter. The [ID8/ID16 investigation](https://github.com/IoannouKon/LUMIXED/blob/a13be828774a817b403499b886a669a2a729bc31/verification/ID16_PUBLICATION_EVALUATION/REPORT.md)
contains the measured comparison.

Controller-active cycles use four exclusive stages:

```text
LOAD_X + GENERATE + LOAD_W_AND_SELECT + STORE_O
```

`LOAD_X` includes initial scale preload in scaled builds. Weight prefetch can
overlap product generation and selection; `LOAD_W` and `SELECT` are independent
activity counters and must not be added to the exclusive stage total.
CPU invocation timing includes a different interval.
The [software guide](../software/tests/README.md#timing-and-tested-scope) explains
the available counters. Simulated memory service is not physical DDR timing.

## Configuration boundaries

[Config.scala](../src/main/scala/Config.scala) defines generated matrix capacities,
formats, B/RF/YS, DMA resources, accumulation, and scaling. The host supplies
actual dimensions, addresses, weight width, and group size through
[RoCC ABI v2](../software/tests/src/lumixed_rocc.h).

The default configuration enables FP32, exact accumulation, deferred scaling,
fixed grouping, and two weight buffers. Optional flexible grouping, zero skipping,
weight bursts, and early buffer release are disabled. They have separate RTL
restrictions and should not be assumed compatible with arbitrary formats or
group scaling. Unsupported packed activation configurations are rejected; signed
W2 **weights** remain supported.

The compact [release evidence](../verification/V1_RELEASE_VALIDATION/README.md)
records a specific B8/RF4/YS4/ID8 FP32 validation matrix. Larger experiments and
their arithmetic, memory, and hardware boundaries remain at the commits listed
in the [research index](research-index.md).
