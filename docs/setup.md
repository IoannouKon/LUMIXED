# Setup and test entry points

LUMIXED is a Chipyard generator under `generators/LUMIXED`, rather than a
standalone SBT project. The integration baseline is the
[Chipyard fork at `19e3ea2e19634407d423128f54c3af816a77db9b`](https://github.com/IoannouKon/chipyard/tree/19e3ea2e19634407d423128f54c3af816a77db9b),
also recorded in [`CHIPYARD.hash`](../CHIPYARD.hash), with its
`LUMIXEDRocketConfig`. Host prerequisites include Linux, the Chipyard
toolchain, Java/SBT, CIRCT, Verilator and a RISC-V bare-metal compiler; follow the
[Chipyard setup documentation](https://chipyard.readthedocs.io/) for those
prerequisites.

## Chipyard workspace

Use a new directory so an existing Chipyard workspace is preserved. Choose
unused workspace and backup names for the commands below:

```bash
git clone --branch feature/lumixed-integration https://github.com/IoannouKon/chipyard.git chipyard-lumixed-v1
cd chipyard-lumixed-v1
git checkout --detach 19e3ea2e19634407d423128f54c3af816a77db9b
./build-setup.sh
source env.sh
```

That Chipyard pin contains an older LUMIXED **tracked directory, not a
submodule**. It does not contain the release guard. Preserve that embedded
copy, then install the standalone repository at the generator path:

```bash
(
  set -e
  test ! -e ../chipyard-lumixed-v1-embedded-LUMIXED
  mv generators/LUMIXED ../chipyard-lumixed-v1-embedded-LUMIXED
  git clone --branch v1-process https://github.com/IoannouKon/LUMIXED.git generators/LUMIXED
  git -C generators/LUMIXED rev-parse HEAD
)
```

The commands select the current `v1-process` working branch. It evolves;
record the printed commit ID with any build or measurement. For the fixed,
tested-RTL release baseline instead, select its exact commit before building:

```bash
git -C generators/LUMIXED checkout --detach a25e23bb76bc3401ea988ce49b943d720829cb90
```

That pinned release predates the directory cleanup documented here.
The nested standalone checkout intentionally differs from Chipyard's tracked
embedded tree. Keep it separate from an existing development workspace.

These are source-based setup instructions, not a newly executed installation
test. Research campaigns retain their own dependency/configuration/toolchain
pins and prepared-host requirements. In an already prepared workspace, source
its `env.sh` and confirm which standalone LUMIXED revision is installed before
building.

The [SoC configuration](https://github.com/IoannouKon/chipyard/blob/19e3ea2e19634407d423128f54c3af816a77db9b/generators/chipyard/src/main/scala/config/LUMIXEDConfigs.scala)
is in the Chipyard workspace at
`generators/chipyard/src/main/scala/config/LUMIXEDConfigs.scala`; LUMIXED's
hardware parameters are in [Config.scala](../src/main/scala/Config.scala).

## Exact-mode Rocket smoke test

The checked-in defaults use FP32 activations, deferred FP16 group scaling and
`ROUNDED_ACCUMULATION=false`. The following test requires those settings,
`Cin >= 256` and `Cout >= 4`. Keep the group-scaling restrictions enforced by
the RTL, including fixed bank grouping and 8-byte DMA.

From the Chipyard root, with the environment loaded:

```bash
cd generators/LUMIXED/software/tests/src

# X[2,256] × W[256,4], FP32 activations, signed W8, FP16 scales, G=128
GROUP_SIZE=128 FAST_VECTORS=1 REBUILD=1 bash ./run_param_test.sh 2 256 4 32 8

# Reuse the matching hardware with runtime W4 and W2
GROUP_SIZE=128 FAST_VECTORS=1 REBUILD=0 bash ./run_param_test.sh 2 256 4 32 4
GROUP_SIZE=128 FAST_VECTORS=1 REBUILD=0 bash ./run_param_test.sh 2 256 4 32 2
```

The runner generates an independent exact reference, builds the bare-metal
harness, runs the Rocket simulator and checks output bits. **This reference
comparison is for exact accumulation.** It does not validate the observed-order
rounded accumulation contract; use the corresponding pinned validation in the
[research index](research-index.md) for that evidence.

The runner changes test macros and creates local files. Use separate worktrees
for parallel experiments. Rebuild after hardware-parameter changes; `REBUILD=0`
is appropriate only for a matching simulator. Logs default to
`software/tests/src/Log/`. The medium Rocket configuration requires the matching
soft-float LP64 compiler/runtime and the documented HTIF/atexit handling. See
the [bare-metal guide](../software/tests/README.md).

To build the simulator separately, run from the Chipyard root:

```bash
source env.sh
make -C sims/verilator -j2 CONFIG=LUMIXEDRocketConfig
```

## Release evidence and historical runners

[V1 release validation](../verification/V1_RELEASE_VALIDATION/README.md)
records separate accelerator-only exact and rounded checks. Its
[`run.sh`](../verification/V1_RELEASE_VALIDATION/run.sh) reruns functional tests
and depends on a prepared host. Its
[finalization command](../verification/V1_RELEASE_VALIDATION/FINALIZATION.md)
audits and packages existing evidence without running those tests or Vivado;
the guide lists the required private artifacts and fixed archive paths.
[Packaging notes](../verification/V1_RELEASE_VALIDATION/PACKAGING.md) describe
the subsequent repository path changes and integrity checks.

The retained [QWEN_VERIFY directory](../software/QWEN_VERIFY/README.md) is a
historical captured-data workflow. Its runner references the removed
`Linear-sw.c` adapter and an external capture dataset; it is not the current
smoke-test entry point. Consult its archived results through the
[research index](research-index.md), rather than treating those old commands as
a portable setup procedure.
