# LUMIXED bare-metal tests

Run a synthetic matrix multiplication through Rocket, the RoCC interface, and
LUMIXED RTL in Verilator. The runner builds the C program, prepares its inputs,
runs the simulator, and checks every output. Begin with the
[Chipyard setup guide](../../docs/setup.md); this script expects the repository
at `<chipyard>/generators/LUMIXED` and the Chipyard toolchain environment loaded.

## Quick start

The checked-in [Config.scala](../../src/main/scala/Config.scala) selects FP32
activations, exact accumulation (`ROUNDED_ACCUMULATION=false`), and deferred
FP16 group scaling. From the Chipyard workspace:

```bash
cd generators/LUMIXED/software/tests/src
GROUP_SIZE=128 FAST_VECTORS=1 REBUILD=1 bash ./run_param_test.sh 2 256 4 32 8
GROUP_SIZE=128 FAST_VECTORS=1 REBUILD=0 bash ./run_param_test.sh 2 256 4 32 4
GROUP_SIZE=128 FAST_VECTORS=1 REBUILD=0 bash ./run_param_test.sh 2 256 4 32 2
```

Each command computes `X[2,256] * W[256,4]`, using two K groups of 128 terms.
The first command rebuilds the simulator; the next two reuse it with different
runtime weight precisions. The C harness is recompiled for each precision;
changing `W_BITS` does not require an RTL rebuild. These are synthetic smoke
tests, not model inference.
If you change the hardware configuration, rebuild before using `REBUILD=0`.

The runner updates dimension, precision, and geometry macros in
`src/lumixed_matmul_test.c` and creates local vectors, firmware, and logs.
Use separate working copies for concurrent runs.

## Arguments and settings

```text
bash ./run_param_test.sh RIN CIN COUT [IN_BITS=16] [W_BITS=8] [debug]
```

| Argument | Meaning |
|---|---|
| `RIN CIN COUT` | Positive matrix dimensions `R K N`; they must fit the hardware's `Rin Cin Cout` capacities |
| `IN_BITS` | `8`, `16`, or `32`; in floating-point mode it must equal the build's `FP_BITS` |
| `W_BITS` | Signed weight precision: `2`, `4`, or `8` |
| `debug` | Optional sixth argument; selects a debug simulator and records a VCD trace |

Always pass `32` explicitly for FP32: the script's omitted-argument default is
`16`. The runner reads the hardware format and geometry from `Config.scala`;
its matrix arguments do not enlarge the RTL's capacities.

| Environment variable | Purpose and default |
|---|---|
| `REBUILD` | `auto` checks source timestamps; `1` forces a build; `0` reuses an existing matching simulator |
| `BUILD_JOBS` | Parallel simulator build jobs; default `1` |
| `CONFIG` | Chipyard configuration; default `LUMIXEDRocketConfig` |
| `FAST_VECTORS` | `1` generates vectors and expected outputs in Python; required for FP32 and group scaling |
| `GROUP_SIZE` | Runtime K-group size, `32`, `64`, or `128`; default `64`; used when scaling is enabled |
| `TEST_SEED` | Deterministic input seed; default `1` |
| `TEST_PATTERN` | `0` uses the default pattern, `1` uses minimum-valued activations, `2` randomizes signed weights |
| `LUMIXED_LOG_DIR` | Log destination; default `software/tests/src/Log/`, grouped by geometry |
| `ROUNDED_ATOL`, `ROUNDED_RTOL` | Explicit absolute/relative error limits for rounded-mode numerical acceptance; both default to `0` |

The simulator uses its default memory service unless `DRAMSIM=1` is requested.
Neither setting measures physical DDR. Logs record the selected settings and
hashes of the simulator, configuration, harness, and generated vectors.

## Buffers and API

The interface computes `X[R,K] * W[K,N] -> O[R,N]` using the following layouts:

| Buffer | Layout and representation |
|---|---|
| `X` | Row-major. Signed integer activations, or raw IEEE binary16/binary32 bits matching the hardware build |
| `W` | Column-major logical order (`n*K + k`), packed continuously into bytes; low bits first, with no padding between columns |
| `O` | Row-major, 32-bit words: signed integer results or raw IEEE binary32 bits |
| Group scales | Raw finite FP16 values in `[ceil(K/G)][N]` group-major order; 8-byte aligned, with the final DMA beat padded to 8 bytes |

W8 uses one signed value per byte; W4 uses two; W2 uses four. Values use
two's-complement encoding, so signed W2 includes `-2` as well as `-1`, `0`, and
`1`. The [Python vector generator](src/prepare_test_vectors.py) implements the
packing and provides a concrete example for partial final bytes.

[lumixed_matmul_test.c](src/lumixed_matmul_test.c) is the complete integration
example. [lumixed_api.h](src/lumixed_api.h) is a header implementation for one
test translation unit: the caller defines `input_t`, `weight_t`, `output_t`,
`IN_BITS`, `W_BITS`, geometry/limit macros, and shared timing state as the example
does. Within that context, configure each operation before executing it:

```c
int base_slots = active_banks_per_row * table_capacity_factor;
int rows = active_parallel_rows;

/* In a group-scaled build, first set the scale buffer and G. */
if (LUMIXED_GROUP_SCALE_MODE && lumixed_set_group_scales(scales, G) != 0)
    return 1;

lumixed_configure_matmul(K, R, N, base_slots, rows, X, W, O);
lumixed_execute_matmul(K, R, N, base_slots, rows, X, W, O);
```

Here `X`, `W`, `O`, `scales`, and `G` are caller-provided buffers/settings. In an
unscaled example, omit the scale setup. `lumixed_configure_matmul()` installs
addresses, dimensions, and execution settings. `lumixed_execute_matmul()` starts
the operation and waits until output DMA completes; its retained arguments do
not replace the preceding configuration call.

[lumixed_rocc.h](src/lumixed_rocc.h) defines **RoCC ABI v2**, using custom-0
instructions. It also exposes `lumixed_read_counter()` and the optional
`lumixed_select_bank_grouping()` helper. Runtime bank regrouping requires a
compatible experimental hardware build; the default fixed-bank build uses its
configured `parallel_rows`. Older command encodings are incompatible with ABI v2.

## What the checks prove

**Exact accumulation.** With `FAST_VECTORS=1`, Python computes an independent
mathematical reference using arbitrary-precision sums. Floating-point results
receive one final FP32 rounding to nearest, ties to even. The C harness requires
bit-for-bit agreement for every output, and the runner also requires a successful
simulator exit. `FAST_VECTORS=0` instead uses the C reference and is restricted
to integer or unscaled FP16 tests.

**Rounded accumulation.** This is an FP32-only hardware build option. The runner
collects every output and checks numerical error against the exact baseline:
`abs(actual - expected) <= ROUNDED_ATOL + ROUNDED_RTOL * abs(expected)` for finite
values. It also checks output completeness and nonfinite-result agreement.
Passing this test establishes the requested numerical tolerance; it does not
verify the accelerator's precise rounded retirement order. The archived
[V1 release validation](../../verification/V1_RELEASE_VALIDATION/README.md)
contains independent retirement-order replay for its recorded rounded cases.

Group-scaled tests require finite activations and finite FP16 scales. Choose
either `GROUP_SCALE_ALIGNED` or `GROUP_SCALE_DEFERRED`; setting both to false
disables scaling. These are build options. `GROUP_SIZE` changes the runtime group
size, not whether scaling hardware exists. Current scaled builds require fixed
banks, 8-byte DMA beats, and the optional zero-skip, burst, and early-release
features disabled, as enforced by the RTL.

## Timing and tested scope

The printed **Hardware run** uses the CPU cycle counter and includes setup and
waiting. `lumixed_execute_matmul_timed()` separately measures the start/wait
interval. Neither is the accelerator's controller-active cycle count.
For controller-active cycles, use:

```text
LOAD_X + GENERATE + LOAD_W_AND_SELECT + STORE_O
```

`LOAD_X` includes initial scale preload in scaled builds. Weight prefetch can
overlap generation and selection. `LOAD_W` and `SELECT` are activity counters;
do not add them together or add them to the exclusive stage total.

The runner exposes integer A8/A16 and FP16/FP32 test paths, subject to the selected
hardware parameters. This does not establish coverage for every parameter
combination. The V1 release validation records FP32, W8/W4/W2, exact/rounded
accumulation, and scaling off/deferred at B8/RF4/YS4/ID8; the small checked-in
smoke configuration is separate from that recorded configuration.

Use the [setup guide](../../docs/setup.md) for the Rocket soft-float ABI and
matching runtime requirements. GGUF affine offsets, model-format conversion,
and a complete llama.cpp backend are outside this test harness. Exact agreement
with this reference does not establish agreement with a model's original
floating-point accumulation order or end-to-end inference quality.
