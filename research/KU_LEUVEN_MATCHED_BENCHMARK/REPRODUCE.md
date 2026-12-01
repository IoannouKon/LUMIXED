# Reproduce the matched benchmark

Use Linux with a C++17 compiler, make, Java, Python 3 and Verilator 5.x. The observed Python environment used NumPy 2.2.6. Use a fresh build directory outside the research worktree. Both emitters write their overlays and RTL to the designated build directory.

Set MATCHED to the absolute path of this directory and BUILD to a fresh absolute build directory.

## KU Leuven RTL

Clone [ternary-lut-dse](https://github.com/KULeuven-MICAS/ternary-lut-dse), check out d88efb3eb2e80b254d9523f3766eb67207ab6c7a, and run git submodule update --init --recursive. Verify that chisel-float resolves to 3bfc89bc5dfa8a9d958266d7a772c5d84c264018. From that checkout use the vendored sbt launcher or an equivalent sbt 1.10.11 invocation.

```sh
java -Xmx1g -jar sbt/bin/sbt-launch.jar \
  "set Compile / unmanagedSources += file(\"$MATCHED/tools/EmitKU.scala\")" \
  "runMain ternarylut.EmitKU $BUILD/ku-rtl int:17:8:2:4 int:1024:32:2:4 int:2048:32:2:4 int:3072:32:2:4 int:1024:32:4:4 int:2048:32:4:4 int:3072:32:4:4 fp32:17:8:2:4 fp32:1024:32:2:4 fp32:2048:32:2:4 fp32:3072:32:2:4" \
  'testOnly ternarylut.matmul.TopTester'
```

The suffix is format:logical-K:physical-N:parallel-tables:keys-per-table. The fixture module packages the original cores. It reorders embedded floating-point modules in the CIRCT output so the dependency package is visible before instantiation.

## LUMIXED RTL

Use a prepared Chipyard 1.15 checkout with a LUMIXEDRocketConfig integrating the standalone sources and a compatible Scala 2.13.16/Chisel 6.7.0 classpath. The emitter expects Chipyard's generator and tapeout assemblies as .classpath_cache/chipyard.jar and .classpath_cache/tapeout.jar, the DRAMSim2 build artifacts under tools/DRAMSim2, and the compiler/plugin artifacts in the supplied compiler cache. It uses the standalone Scala sources at this worktree revision, compiles a private Chisel overlay with benchmark-only configuration classes, and runs Chipyard's normal Verilog generation path. This is a prerequisite on a clean machine. Prepare these assemblies from the Chipyard checkout before reproducing the run. Put Java, CIRCT firtool 1.75.0 and the Chipyard toolchain on PATH. Set CY to the Chipyard directory and SCALA_CACHE to the compiler/plugin cache directory.

```sh
python3 "$MATCHED/tools/elaborate_lumixed.py" --chipyard "$CY" --compiler-cache "$SCALA_CACHE" \
  --case compact --format int --out "$BUILD/lumixed-compact-int"
python3 "$MATCHED/tools/elaborate_lumixed.py" --chipyard "$CY" --compiler-cache "$SCALA_CACHE" \
  --case wide --format int --out "$BUILD/lumixed-wide-int"
python3 "$MATCHED/tools/elaborate_lumixed.py" --chipyard "$CY" --compiler-cache "$SCALA_CACHE" \
  --case compact --format fp32 --out "$BUILD/lumixed-compact-fp32"
```

## Verification and cycle measurement

```sh
bash "$MATCHED/tools/run_matrix.sh" "$BUILD"
python3 "$MATCHED/tools/summarize.py" --results "$BUILD"
python3 "$MATCHED/tools/record_provenance.py" --build "$BUILD" \
  --chipyard "$CY" --destination "$BUILD/provenance.json"
```

The scripts generate inputs and run the actual HDL. Artifact directories contain command logs, emitted RTL, executable builds and binary fixtures for local replay. The committed results contain counters and hashes. Match logical input hashes and bitwise or numerical outputs before accepting timing rows. Emitted-source and simulator hashes can vary across toolchains, repository paths and worktree line endings. Use them to audit the recorded build within its environment. See [boundary definitions](BOUNDARY.md) for what the counters include.

To rerun only the smaller integer comparison, call the core runner with `--format int --suite qwen --engine ku2 --engine lumixed-compact-1` and set `--out` and `--csv`. Repeating `--workload` selects named projections within the suite. The benchmark exits nonzero when a case fails and preserves every attempted row. A weighted comparison appears only when all five projections pass for both engines. Allow several minutes to compile the independent Verilator variants. Use one benchmark process per build cache.
