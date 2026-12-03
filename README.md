# LUMIXED

**A lookup-table accelerator for mixed-precision matrix multiplication on Rocket.**

LUMIXED computes `X[R,K] × W[K,N] → O[R,N]` with integer or floating-point
activations and packed signed **W8, W4, or W2 weights**. It builds tables of
activation products, then reuses them across output columns. Weight precision
changes at runtime; lower precision allows more activations to remain resident
in the same product-table capacity.

This repository contains the Chisel generator, bare-metal software, a Python
cycle estimator, documentation, and compact release evidence. Hardware generation
and Rocket simulation use the separate [Chipyard integration](docs/setup.md).

> **V1 release:** [`v1.0.0`](https://github.com/IoannouKon/LUMIXED/tree/v1.0.0)
> fixes the accelerator revision used by the Chipyard integration. The
> [changelog](CHANGELOG.md) records the release preparation.

## Start here

| Goal | Guide |
|---|---|
| Understand the datapath and arithmetic | [Architecture](docs/architecture.md) |
| Set up Chipyard and run a GEMM | [Setup](docs/setup.md) · [Bare-metal tests](software/tests/README.md) |
| Integrate the C interface | [Software](software/README.md) · [API and buffers](software/tests/README.md#buffers-and-api) |
| Estimate controller-active cycles without RTL | [Performance model](Performance_Model/README.md) |
| Inspect validation and completed experiments | [Release validation](verification/V1_RELEASE_VALIDATION/README.md) · [Pinned research index](docs/research-index.md) |

## Architecture at a glance

### Rocket integration

The CPU programs LUMIXED through custom RoCC instructions. The accelerator's
TileLink DMA loads activations, packed weights, and optional FP16 scales, then
writes the output matrix. Local buffers separate memory transfers from product
generation and selection.

![Rocket core controlling LUMIXED through RoCC, with a TileLink DMA path to system memory.](docs/assets/lumixed-system.png)

*Logical integration view; the CPU cache path is abstracted.*
[Full-size image](docs/assets/lumixed-system.png) · [SVG](docs/assets/lumixed-system.svg)

### Banked product reuse

![LUMIXED banks and parallel rows, with double-buffered weights, product generation, table selection, group scaling and output writeback.](docs/assets/lumixed-banked-architecture.png)

*`B` banks process K positions in parallel; `YS` rows share decoded weights.
`PG` generates products and `SEL` selects them. Here, `LUT` means a product table
stored in SRAM, not an FPGA logic-LUT resource.*
[Full-size image](docs/assets/lumixed-banked-architecture.png) · [SVG](docs/assets/lumixed-banked-architecture.svg)

For each active row group, the controller:

1. **Loads an activation window and builds its tables.** Even-magnitude products
   are generated once. Odd weights are reconstructed during selection with a
   signed correction.
2. **Sweeps output columns.** A decoded weight selects a product in each active
   bank and is reused across the parallel rows. Two weight buffers overlap
   fetching with selection; partial sums remain in output SRAM.
3. **Advances through K and writes completed outputs.** Optional group scaling
   applies FP16 scales to the appropriate contributions before final accumulation.

`B × YS` is the physical product-lane count. Actual useful throughput also depends
on row/tail utilization, table generation, memory readiness, and scaling capacity.
The [RTL walkthrough](docs/architecture.md) explains the finite floating-point
representation, sign handling, accumulation, and DMA boundaries.

### Why weight precision changes residency

For the standard W8/W4/W2 FP build, the maximum resident positions per bank are
`L_max = RF × 2^(8 − w)`, where `RF` is the table-capacity factor and `w` is the
weight width. At RF4:

| Runtime weights | Signed values | Maximum positions per bank |
|---|---|---:|
| W8 | −128 … 127 | 4 |
| W4 | −8 … 7 | 64 |
| W2 | −2 … 1 | 256 |

These are table-capacity limits, not guaranteed occupancy or speedup factors.
K tails and aligned scaling can shorten a window. Lower precision changes both
packed weight traffic and the number of activation windows; it does not add
physical product lanes. See [capacity and scheduling](docs/architecture.md#capacity-and-scheduling).

![Four-step example of activation-window reuse across output columns and alternating weight buffers.](docs/assets/lumixed-window-reuse.png)

*Illustrative B3/YS2 example. The diagram's `G = 2` means resident activation
positions per bank (`L` in this documentation), not quantization group size.
Panel (d) processes column 0 of the final K window after the previous window
has visited every column. Its “Final output” is a completed internal sum;
output DMA waits for all columns to drain. This is a scheduling illustration,
not a measured hardware configuration.*
[Full-size image](docs/assets/lumixed-window-reuse.png) · [SVG](docs/assets/lumixed-window-reuse.svg)

## Configuration and numerical scope

| Feature | Selection and scope |
|---|---|
| Activations | Integer INT8/INT16 or FP16/FP32 paths, subject to build constraints; compatible integer input widths use the runtime API |
| Weights | Runtime signed W8/W4/W2; W2 includes **−2**, not only ternary values |
| Geometry and memory | Build-time `B`, `RF`, `YS`, DMA source slots, and matrix capacities |
| Floating-point accumulation | Build-time exact accumulation with final FP32 rounding, or FP32 rounded accumulation |
| Group scaling | Optional FP16 scales; build-time aligned/deferred mode, runtime group size 32/64/128 |

The checked-in [Config.scala](src/main/scala/Config.scala) defaults to **FP32,
B4/RF4/YS1/ID2, exact accumulation, and deferred group scaling**, with capacities
R32/K256/N32. Experimental options and their restrictions are described in the
[architecture guide](docs/architecture.md#configuration-boundaries).

Rounded accumulation rounds intermediate subtotals or fragments and depends on
retirement order. It can differ substantially from an exact sum under cancellation
or intermediate overflow. Read the [numerical evidence](https://github.com/IoannouKon/LUMIXED/blob/3070f34481f0bc792a62cdf9cbdd71f9bfcd91bd/verification/ROUNDED_NUMERICAL_ACCURACY/REPORT.md)
before choosing an arithmetic contract.

## Run an existing example

After completing the [Chipyard setup](docs/setup.md), run from that workspace
with the checked-in exact/scaled defaults:

```bash
cd generators/LUMIXED/software/tests/src
GROUP_SIZE=128 FAST_VECTORS=1 REBUILD=1 bash ./run_param_test.sh 2 256 4 32 8
```

This runs an FP32 × W8 GEMM with two K groups of 128 terms and checks output bits
against an independent exact reference. The [test guide](software/tests/README.md)
covers W4/W2 reuse, buffers, build requirements, and rounded-mode acceptance.
The runner updates test macros and creates local build/vector/log files.

For a standalone Python cycle estimate, from this repository's root:

```bash
python3 Performance_Model/Model.py \
  --r 4 --k 1024 --n 2048 --b 8 --rf 4 --ys 4 --id 8 --w 4 --scale off
```

The shipped model has its own historical exact-mode calibration and guarded
domain. Its [guide](Performance_Model/README.md) distinguishes it from the later
finalized research estimator.

## Validation and research

The archived [V1 release checks](verification/V1_RELEASE_VALIDATION/README.md)
record **12 passing GEMMs and 180 matching output words** for FP32,
B8/RF4/YS4/ID8, W8/W4/W2, exact/rounded accumulation, and scaling OFF/deferred ON.
They also check precision changes without reset and supported-RTL equivalence.
These are accelerator-only checks with deterministic TileLink service; they do
not establish coverage of every configuration in the generator.

The [research index](docs/research-index.md) links the completed numerical,
Rocket-cycle, DMA, KU Leuven, precision-specialized Gemmini, scaling-lane, FPGA,
and estimator campaigns at fixed commits. Weighted projection results are
synthetic workload estimates, not measured complete LLM inference. Routed timing
estimates and vectorless power estimates are not board measurements.

## Repository map

| Path | Contents |
|---|---|
| [src/main/scala/](src/main/scala/) | Production Chisel RTL at its integration path |
| [software/](software/README.md) | RoCC API, bare-metal tests, and clearly labeled historical capture tools |
| [Performance_Model/](Performance_Model/README.md) | Python estimator and compact calibration inputs |
| [verification/V1_RELEASE_VALIDATION/](verification/V1_RELEASE_VALIDATION/README.md) | Release reports, logs, manifests, and compact reused PPA inputs |
| [docs/](docs/README.md) | Setup, architecture, research provenance, and diagrams |

Historical comparison hardware and large experiment archives remain in Git
history and on their research branches. The [research index](docs/research-index.md)
records their exact locations.

## Background and editable diagrams

- [Original LUMAX repository](https://github.com/IoannouKon/LUMAX)
- [Original LUMAX thesis](https://dspace.lib.ntua.gr/xmlui/handle/123456789/63885)
- [Original editable draw.io document](docs/assets/lumixed-v1-diagrams.drawio)
- [Figure inventory and export instructions](docs/assets/README.md)


## Licensing

Copyright (c) 2026 IoannouKon for the original LUMIXED accelerator RTL in
`src/main/scala/` and the owner-created draw.io diagrams and their PNG and SVG
exports. These works are covered by the [Apache License 2.0](LICENSE),
including the byte-identical copies at the frozen `v1.0.0` tag
(`7b4c868c6567bc67ab4b83c76dde5b180e172bfb`). The tag's Git tree predates the
license notice. See [licensing and attribution](docs/licensing.md) for the exact
scope, third-party notices, and remaining distribution questions.
