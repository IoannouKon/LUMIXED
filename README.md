# LUMIXED

**LUT-based mixed-precision matrix multiplication accelerator for quantized neural networks.**

LUMIXED reuses activation–weight products stored in banked tables. Packed signed
W8/W4/W2 weights select those products at runtime; lower weight precision allows
more activation positions to occupy the same table capacity. The accelerator
connects to Rocket through RoCC and transfers operands and outputs with TileLink DMA.

This standalone repository contains the accelerator generator, software, a Python
performance estimator, and compact V1 validation evidence. Hardware generation
and Rocket simulation use the separate [Chipyard integration](https://github.com/IoannouKon/chipyard/tree/feature/lumixed-integration).

> **V1 preparation:** `v1-process` organizes the validated release candidate from
> [`a25e23b`](https://github.com/IoannouKon/LUMIXED/commit/a25e23bb76bc3401ea988ce49b943d720829cb90).
> This cleanup changes packaging and navigation. It does not create a V1 tag.

## Start here

| Task | Entry point |
|---|---|
| Set up Chipyard and run the existing exact-reference smoke test | [Setup guide](docs/setup.md) |
| Configure or inspect the accelerator | [Config.scala](src/main/scala/Config.scala), [LUMIXED_Top.scala](src/main/scala/LUMIXED_Top.scala) |
| Use the RoCC software API | [Software guide](software/README.md), [lumixed_api.h](software/tests/src/lumixed_api.h) |
| Estimate cycles in Python | [Performance model](Performance_Model/README.md) |
| Inspect the V1 checks and their reproduction limits | [Release validation](verification/V1_RELEASE_VALIDATION/README.md), [finalization prerequisites](verification/V1_RELEASE_VALIDATION/FINALIZATION.md) |
| Find numerical, cycle, competitor, and FPGA campaigns | [Pinned research index](docs/research-index.md) |
| Review this organization change | [Changelog](CHANGELOG.md), [packaging checks](verification/V1_RELEASE_VALIDATION/PACKAGING.md) |

## Hardware scope

| Feature | Configuration |
|---|---|
| Activation paths | Integer INT8/INT16 or floating-point FP16/FP32, subject to elaboration constraints |
| Weight precision | Runtime signed W8/W4/W2, including the signed W2 value −2 |
| Parallelism | Configurable banks per row (`B`), table capacity factor (`RF`), and parallel rows (`YS`) |
| Floating-point accumulation | Exact accumulation with final FP32 rounding, or an optional FP32 rounded accumulation path |
| Group scaling | Optional FP16 group scales; group size 32, 64, or 128 at runtime in scaled builds |
| Integration | RoCC ABI v2, TileLink DMA, bare-metal C |

See [Config.scala](src/main/scala/Config.scala) for enabled defaults and constraints.
Supported options have different validation coverage. In particular, runtime
weight precision does not imply support for arbitrary packed activation widths.

The compact release campaign covers FP32, exact/rounded accumulation, scaling
OFF/deferred ON, and W8/W4/W2 on B8/RF4/YS4/ID8: **12 GEMMs and 180 output words
passed their intended references**, including precision changes without reset.
These are archived accelerator-only checks with deterministic TileLink service.
The [release report](verification/V1_RELEASE_VALIDATION/README.md) records their
scope, source identity, and reuse of existing PPA measurements.

Rounded accumulation depends on retirement order and can differ from an exact
sum, especially under cancellation or intermediate overflow. The
[numerical investigation](https://github.com/IoannouKon/LUMIXED/blob/3070f34481f0bc792a62cdf9cbdd71f9bfcd91bd/verification/ROUNDED_NUMERICAL_ACCURACY/REPORT.md)
documents that contract and its limitations.

## Repository layout

| Path | Contents |
|---|---|
| `src/main/scala/` | Production Chisel RTL, at its existing integration path |
| `software/tests/` | C API, bare-metal examples, and exact-reference test runner |
| `software/QWEN_VERIFY/` | Historical capture runner, retained with its compatibility caveat |
| `Performance_Model/` | Current estimator and the compact source CSVs needed for calibration |
| `verification/V1_RELEASE_VALIDATION/` | Release checks, logs, manifests, and compact reused PPA inputs |
| `docs/` | Setup, navigation, research provenance, and a location for future figures |

Large historical implementation archives and comparison hardware remain at
their original pinned commits and research branches. The
[research index](docs/research-index.md) links both the latest completed
campaigns and the exact older directories removed from this working tree.
Git history is preserved.

The model here retains its existing calibration; the later finalized estimator
is separately indexed on its research branch. Publication-scale projection
results are weighted synthetic workloads, not measured complete LLM inference.
Routed timing estimates and vectorless power estimates are not board measurements.

## Background

- [Original LUMAX repository](https://github.com/IoannouKon/LUMAX)
- [Original thesis](https://dspace.lib.ntua.gr/xmlui/handle/123456789/63885)
- [Documentation index](docs/README.md)
