# LUMIXED V1 documentation

Start with the [project overview](../README.md), then choose the entry point for
the work you want to do.

| Task | Guide or source |
|---|---|
| Follow the datapath, residency, arithmetic and DMA | [Architecture walkthrough](architecture.md) |
| Set up the Chipyard integration and run an exact-mode smoke test | [Setup and test entry points](setup.md) |
| Configure capacities, formats and optional features | [Config.scala](../src/main/scala/Config.scala) |
| Read the accelerator implementation | [RTL sources](../src/main/scala/) |
| Use the RoCC software interface | [Bare-metal test guide](../software/tests/README.md) and [C API](../software/tests/src/lumixed_api.h) |
| Use the model shipped in this checkout | [Performance model guide](../Performance_Model/README.md) |
| Find completed research and its exact source revision | [Research index](research-index.md) |
| Read the small V1 release validation | [Validation results](../verification/V1_RELEASE_VALIDATION/README.md) |
| Finalize existing evidence on the prepared host | [Finalization guide](../verification/V1_RELEASE_VALIDATION/FINALIZATION.md) |
| Understand this repository's evidence-path organization | [Packaging notes](../verification/V1_RELEASE_VALIDATION/PACKAGING.md) |
| View, edit or reproduce the supplied draw.io figures | [Diagram source and exports](assets/README.md) |

## Arithmetic and test scope

`ROUNDED_ACCUMULATION=false` selects exact accumulation with one final FP32
rounding. The ordinary bare-metal runner compares with that exact reference.
Rounded FP32 builds instead round subtotals or fragments and retire FP32
addition/FMA updates; their validation must account for the observed retirement
order. The [pinned numerical investigation](research-index.md#research-campaigns)
documents both contracts and their limitations.

Research reports describe the configurations and memory service actually used.
Their cycle counts, hardware estimates and numerical results should be read
with those boundaries. The research index includes historical paths removed
from the working tree, so earlier evidence remains accessible by commit.
