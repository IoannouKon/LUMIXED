# Software

| Path | Purpose |
|---|---|
| [tests/](tests/README.md) | RoCC ABI v2 headers, bare-metal example, and exact-reference smoke tests |
| [tests/src/lumixed_api.h](tests/src/lumixed_api.h) | Accelerator configuration and execution API |
| [tests/src/lumixed_rocc.h](tests/src/lumixed_rocc.h) | Commands, status, and counters |
| [QWEN_VERIFY/](QWEN_VERIFY/README.md) | Historical captured-input runner, retained for provenance |

Start with the [setup guide](../docs/setup.md). Hardware builds and Rocket
simulation run inside the separate Chipyard integration workspace.

The bare-metal test runner compares outputs to an exact arithmetic reference;
its documented smoke path uses `ROUNDED_ACCUMULATION=false`. For the archived
checks of rounded retirement-order semantics, see
[V1 release validation](../verification/V1_RELEASE_VALIDATION/README.md).

`QWEN_VERIFY` still depends on the obsolete `Linear-sw.c` layout and an external
capture dataset. Its historical commands are not the current release-validation
entry point. A full llama.cpp backend is outside this repository's release scope.
