# LUMIXED software

This directory contains the RoCC host interface and a bare-metal matrix
multiplication example for `X[R,K] * W[K,N] -> O[R,N]`. The Rocket CPU configures
the accelerator; LUMIXED loads the buffers through DMA and writes the result.

## Start here

1. Follow the [setup guide](../docs/setup.md) to prepare the Chipyard workspace
   and RISC-V toolchain.
2. Run the [exact-mode smoke test](tests/README.md#quick-start) for signed
   W8, W4, and W2 weights.
3. Use the [API and buffer guide](tests/README.md#buffers-and-api) when adapting
   the example to your own matrices.

## Files and entry points

| Path | Purpose |
|---|---|
| [tests/README.md](tests/README.md) | Commands, data layouts, reference modes, and counter definitions |
| [tests/src/run_param_test.sh](tests/src/run_param_test.sh) | Build and run a parameterized Rocket/Verilator test |
| [tests/src/lumixed_matmul_test.c](tests/src/lumixed_matmul_test.c) | Complete example: allocate buffers, configure, execute, and verify |
| [tests/src/lumixed_api.h](tests/src/lumixed_api.h) | Higher-level configuration and execution helpers |
| [tests/src/lumixed_rocc.h](tests/src/lumixed_rocc.h) | RoCC ABI v2 commands, completion, and counters |
| [tests/src/prepare_test_vectors.py](tests/src/prepare_test_vectors.py) | Synthetic inputs, packed weights, and independent mathematical reference |
| [QWEN_VERIFY/](QWEN_VERIFY/README.md) | Historical captured-input tools and validation records |

## Formats and validation scope

The hardware build selects integer, FP16, or FP32 activations, its geometry,
and its accumulation/scaling mode. Signed W8/W4/W2 precision is selected at
runtime within a compatible build. W2 includes `-2`, `-1`, `0`, and `1`.
Floating-point builds return raw FP32 output words; optional group scales are
finite FP16 values. See [Config.scala](../src/main/scala/Config.scala) for the
build parameters and [the test guide](tests/README.md) for software layouts.

The documented smoke test uses exact accumulation. Rounded mode has a separate
numerical acceptance path in the general runner; bit-exact replay of rounded
retirement order is recorded in [V1 release validation](../verification/V1_RELEASE_VALIDATION/README.md).
That validation documents the tested configurations and their limits.

`QWEN_VERIFY` retains dependencies on the obsolete `Linear-sw.c` layout and an
external capture dataset. Use it as historical provenance, not as the current
setup procedure. This directory does not provide a complete llama.cpp backend
or automatic conversion from GGUF affine quantization formats.
