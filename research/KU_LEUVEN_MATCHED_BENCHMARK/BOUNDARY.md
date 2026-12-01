# Workload and boundary

## Common numerical task

Both generated RTLs receive the same row-major activation values and logical K-by-N weights. Each weight is −1, 0 or +1. LUMIXED consumes a continuous column-major stream of two-bit two's-complement weights. KU Leuven consumes its published radix-three/symmetry keys grouped over two K samples. The fixture generator round-trips both encodings and checks all output words against an independent INT64 dot product. The output contract is INT32 for the integer run. R=1 uses the first row and the same weights as R=4 for each shape. Pack and initialization of the external fixture occur before the measured interval.

FP32 uses dyadic activations x=q × 2⁻⁸, with integer q in [−128,127]. Even the largest complete sum is bounded by 393,216 integer units, below the FP32 significand's exact range. This controls for accumulation order and distinguishes plumbing or arithmetic defects from rounding choices. The comparison accepts the two signs of zero, records raw bit differences, and requires exact equality of finite numerical outputs. General FP32 distributions, special values, loss of significance and model accuracy require separate tests. The KU FP top uses zero optional adder pipeline registers and two parallel tables. This configuration requires its own clock characterization. Pipelined FP variants have a separate ramp-down and retirement contract and were outside these runs.

| Workload | K | N |
|---|---:|---:|
| Q | 1,024 | 2,048 |
| KV | 1,024 | 1,024 |
| O | 2,048 | 1,024 |
| Gate/Up | 1,024 | 3,072 |
| Down | 3,072 | 1,024 |

These are synthetic independent projections. Every calculation uses RNK logical scalar terms, including zero weights, and one term means one MAC-equivalent. No model is downloaded or run.

## Comparable completion criterion

Each design begins with input operands resident in its deterministic test feeder. The observable finish is the delivery of every output into the test collector. Count accelerator initialization, native computation and output collection. This is a *resident-data harness measurement* and excludes model execution, serialization of the corpus, platform boot, host elapsed time and DDR. We also report the native subintervals for explanation.

- LUMIXED uses the real production RoCC front end, TileLink DMA, table generation, output SRAM and performance counters. A simple ordered 64-bit responder accepts one request per cycle, with configurable response latency. The primary condition uses one cycle. The six-cycle sensitivity is the same design and stimulus. The measurement includes reset, setup, START, output writes and acknowledgments. Counter reads follow the timed interval. The test validates transaction types, address regions, source ID reuse and exact one-time output byte writes.
- KU Leuven uses the original deterministic native activation/key ports and output register file. A feeder drives requested activations and encoded keys every scheduled edge. Each R row is replayed serially through one GEMV core. Full K is elaborated for each of the three reduction sizes. N is blocked into 32-column slabs, keeping feedback in the core for the whole reduction. Count two reset cycles, native start/compute/drain and one explicit cycle per collected output word for every row and slab. Record committed column-group enables and require the exact expected count. The distinct activation group count tracks observed input block indices.

The two feeders use different service models under the common functional contract and timed completion criterion. KU exposes deterministic multioperand ports with no backpressure. For integer μ=2, L=2, J=4 it presents 4 bytes of activations plus four bytes of keys per scheduled cycle. This fits an 8-byte instantaneous input envelope, but KU still assumes separate aligned lanes and immediate delivery. LUMIXED communicates over the single request/response path and drains masked output stores. The larger integer KU case presents 16 bytes per scheduled cycle. The FP32 KU case presents 20 bytes per scheduled cycle. The KU and LUMIXED output collection paths and modeled service latencies also differ. The cycle ratios are conditional on the specified resident-data harness. Matched memory and device resources require a separate implementation. The current RTL interfaces block an arbitrary shared backpressured SRAM or external-memory comparison without a feeder adapter and a new experiment.

## Counter interpretation

LUMIXED's weight-load and selection counters overlap. Use the union counter in phase sums. The union minus selection-with-pipeline cycles measures idle selection cycles in the window and can include scheduler and service effects. The separate activation load, table generation and output stores are measured controller phases. The unclassified residue includes initialization and completion control. KU lays table construction on the scheduled activation path and overlaps it with native pipelining. Its separated costs are reset, non-retiring core cycles and readout. Non-retiring cycles include startup and drain. Neither DUT has wall-clock latency or measured power in this experiment.

LUMIXED's START handshake is `cycles - setup_cycles - active_cycles`. The active interval equals `load_x + generate + weight_select_overlap + store_output + unclassified_active`. KU's interval equals `reset_cycles + core_cycles + readout_cycles`, with `retire_cycles` included in `core_cycles`. These identities let readers audit the different phase boundaries without double counting.

For native service utilization, divide useful terms by native peak terms per cycle times the stated measured interval. KU's peak is 2LJ for one core. LUMIXED's active peak is B × min(R, YS) and may overstate the last partial row group. Switching and bus occupancy require separate measurements.
