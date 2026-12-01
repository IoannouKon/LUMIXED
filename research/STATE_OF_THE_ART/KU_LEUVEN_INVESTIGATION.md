# KU Leuven ternary LUT DSE feasibility

**Implement this reference first on U250.** A common-domain integer experiment is the shortest valid path. FP32 is a second gate and the more relevant direct comparison for the journal configurations.

## Repository inspection

The pinned top-level commit is d88efb3eb2e80b254d9523f3766eb67207ab6c7a, with chisel-float gitlink 3bfc89bc5dfa8a9d958266d7a772c5d84c264018. The RTL license is Solderpad Hardware License 0.51. Requirements are Java 17 per README, sbt 1.10.11, Scala 2.13.14, Chisel 6.4.0, ChiselTest 6.0.0 and ScalaTest 3.2.19. The tree vendors sbt launchers. Use git submodule update --init --recursive to populate the dependency. The README's init command registers it. Isolate the classpath from Chipyard. [Pinned source](https://github.com/KULeuven-MICAS/ternary-lut-dse/tree/d88efb3eb2e80b254d9523f3766eb67207ab6c7a)

The pinned dependency checkout defines FP32 in fp_unit/DataType.scala. FpAddFp.scala binds SystemVerilog black boxes with bundled package and rounding resources. fp_add.sv selects RNE. Emission requires the Chisel and CIRCT stages plus compilation of those SystemVerilog resources in package dependency order. [Pinned FP dependency](https://github.com/KULeuven-MICAS/chisel-float/tree/3bfc89bc5dfa8a9d958266d7a772c5d84c264018)

## Build and verification result

The lightweight probe compiled the pinned repositories and elaborated both INT8 and FP32 full cores with sbt 1.10.11, OpenJDK 20.0.2 and firtool 1.62.0. The small upstream INT8 regression passed with Verilator 5.022. It tests a length-40 vector and eight output columns with the published V1 datapath. The emitted FP32 core uses one FP pipeline register. Slang 11.0.0 checked both packaged SystemVerilog outputs with zero errors, with warnings in the FP case. WSL timeouts prevented confirmation of the final FP package with Verilator lint. The FP32 datapath still needs Verilator value and timing validation at the proposed workload sizes. [Probe evidence](sources/ku_leuven_probe.json)

Run the probe from the pinned KU Leuven checkout, substituting the absolute research file path. The probe only adds an unmanaged emitter source to the temporary sbt invocation. FIRRTL embeds the FP dependencies below the generated core, so the emitter puts the FP package first and removes the auxiliary file list from the combined SystemVerilog file. [Emission source](sources/KULeuvenProbe.scala)

```bash
git submodule update --init --recursive
sbt 'set Compile / unmanagedSources += file("/absolute/research/STATE_OF_THE_ART/sources/KULeuvenProbe.scala")' \
  'runMain ternarylut.KULeuvenProbe int' \
  'runMain ternarylut.KULeuvenProbe fp32' \
  'testOnly ternarylut.matmul.TopTester'
verilator --lint-only -Wno-fatal --top-module MatMulTop generated/probe-int/MatMulTop.sv
verilator --lint-only -Wno-fatal --top-module MatMulTopFP generated/probe-fp32/MatMulTopFP.sv
```

## Modules and interfaces

| Repository path | Finding |
|---|---|
| src/main/scala/ternarylut/EmitVerilog.scala | The default emitter emits an FP16 combinational LUT generator at μ=2. A harness-only full-core emitter must instantiate MatMulTop or MatMulTopFP and record the backend and emitted file set. |
| src/main/scala/ternarylut/lutgen/ | V1 optimizes arithmetic, V2 writes explicit expressions and V3 wraps pre-generated integer Verilog for selected μ. The matmul datapaths use V1. |
| src/main/scala/ternarylut/matmul/MatMulTop.scala | One activation vector, start/done and address counters. An external feeder drives activation groups and keys on the specified cycle. Outputs are INT32 registers. |
| src/main/scala/ternarylut/matmul/MatMulTopFP.scala | The type parameter controls input and output FP width. The controller exposes activation/key ramp-down acknowledgments and all-outputs-received. It expects deterministic feeds. |
| src/main/scala/ternarylut/matmul/MatMulDatapathSplitted*.scala | Parallel MUX fetch, tree reduction across L tables per key and recursive accumulation across tiles. The FP version uses chisel-float adders for table construction, reduction and feedback. |
| src/main/scala/ternarylut/matmul/TopMM.scala | Black-box wrapper expects an externally generated Verilog file at a fixed path. Use the Chisel source top for the initial experiment. |
| src/test/scala/ternarylut/matmul/MatmulUtil.scala | Ternary key encoder and software reference. Follow its zero convention and key ordering. |
| src/test/scala/ternarylut/matmul/TopTesterINT.scala and TopTesterFP.scala | Verilator with VCD annotations. INT checks exact outputs. The checked-in FP test configures two pipeline registers, while the README limits verified FP alignment to one. Treat the stock FP test as a diagnostic and require independent numerical acceptance. |
| Tracked tree | No turnkey U250 script, DMA, memory hierarchy, RoCC interface or production host driver was found. |

A group of μ activations has (3^μ−1)/2 stored nonzero partial sums plus an implicit zero. The key selects an entry and its sign. μ=2/3/4 yield 4/13/40 stored values and 4/5/7 key bits per group, including the sign convention. The nominal issue rate is LμJ scalar-product equivalents per scheduled cycle for L LUTs and J parallel key fetches per LUT. Key bytes, padding and output-register allocation are material components of the comparison. [Paper §§II-B, III, IV, VI-C and VII](https://arxiv.org/html/2604.25183)

The tiled feedback paths initialize their output registers through reset and retain values when disabled. Reset and reinitialize between independent invocations unless the exact configuration is shown to clear its accumulators on start. Verify both repeat and reset behavior before reporting steady-state throughput. Charge required reset and drain cycles in the repeated-invocation benchmark. [INT datapath](https://github.com/KULeuven-MICAS/ternary-lut-dse/blob/d88efb3eb2e80b254d9523f3766eb67207ab6c7a/src/main/scala/ternarylut/matmul/MatMulDatapathSplitted.scala) · [FP datapath](https://github.com/KULeuven-MICAS/ternary-lut-dse/blob/d88efb3eb2e80b254d9523f3766eb67207ab6c7a/src/main/scala/ternarylut/matmul/MatMulDatapathSplittedFP.scala)

## Feasibility gates

1. Compile pinned Chisel and dependency, run upstream LUT and INT Verilator tests, and retain the original FP test log. In a separate harness emitter use one FP pipeline register and inspect timing. A combinational instance is a separate experiment and needs independent schedule and timing validation. Confirm all FP dependency/resource files are emitted.
2. Begin with μ=2, L=2, J=4, reduction length 16 and eight columns. Exercise multiple tiles and odd K/N next. Implement an external cycle-driven feeder based on the upstream tester. Require deterministic bounded completion, correct ramp-down, exactly-once outputs and all values checked against independent goldens.
3. Set LUMIXED to INT8 activations, INT32 outputs, unscaled dense W2, using only −1, 0, +1. The extra signed W2 value −2 has no KU Leuven encoding. A signed INT8 ternary dot has magnitude at most 393,216 at K≤3072. Verify intermediate RTL widths with directed cases before claiming integer exactness.
4. Elaborate FP32 input and FP32 output in both designs and rerun the same checks. The KU Leuven FP path rounds in native additions. Use a shared exact subset of bounded dyadic inputs, then use each native evaluation order on representative finite FP32 data and a common mathematical reference with predeclared error criteria. Do not redesign the FP accumulator. An INT-only result has a narrower valid scope if FP32 fails.
5. Report core latency and an on-chip common-feeder experiment. Full system parity would require a memory/control shell unfamiliar to the reference and is optional. The current Rocket runs are valuable independent evidence. Use the same registered benchmark shell per comparison, with clearly accounted native adapters, and require observable outputs, setup/hold closure and fragment-level numerical checks.

TeLLMe v2 offers an FPGA-native systems reference under a different integer/ternary protocol. Its published HLS source exposes the linear engine in src/linear.hpp. Using it as a U250 core baseline requires isolating that engine from the KV260 system and recording generated RTL and tool differences. LUT-LLM offers an artifact for a separate vector-quantized mathematical problem. The ETH addition-based ternary design and a transparent sign-select dot are secondary controls. FIGLUT and MxGLUT are conceptual baselines with public runnable RTL unconfirmed. [TeLLMe v2 HLS source](https://github.com/UCI-CORSA/TeLLMe_FPGA_2026/blob/6d706edc19e53955a8500b4c374427786d380f97/src/linear.hpp) · [ETH artifact](https://github.com/fpgasystems/ternaryLLM) · [Benchmark protocol](MATCHED_BENCHMARK_PLAN.md)
