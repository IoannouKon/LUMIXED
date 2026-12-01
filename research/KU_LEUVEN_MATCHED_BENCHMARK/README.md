# LUMIXED and KU Leuven matched RTL benchmark

Two independent RTLs process the same signed INT8 activations and ternary weights, with each INT32 output checked against a host reference. A second suite uses exactly representable dyadic FP32 values. Each projection is measured independently at R=1 and R=4. The suite measures completion from resident test data and keeps the native interfaces and data-movement costs visible.

At R=1, KU Leuven finishes every integer projection in fewer cycles at the tested widths. At R=4, paired native issue widths match and LUMIXED uses 0.51% and 1.13% fewer weighted resident-data cycles in the compact and wide pairs. Those margins are smaller than the effect of the KU collector. Establishing a compute-core or shared-memory lead requires a common feeder and collector. Start the U250 study with the 16-term integer pair, then add the 32-term pair to measure the cost of scaling and feeding wider cores.

- [Results and interpretation](RESULTS.md)
- [Workload, numerical contract and measurement boundary](BOUNDARY.md)
- [Reproduction and toolchain](REPRODUCE.md)
- [Deferred U250 implementation plan](FPGA.md)
- [Verification, raw counters and paired comparisons](results/)
- [Portable elaboration, benchmark and reporting tools](tools/)
- [Registered wrappers, configuration and U250 Tcl](fpga/)

Production sources are anchored at LUMIXED `13c701bce0dc2e45fd0dba9877b65ab35b2beae8` and KU Leuven `d88efb3eb2e80b254d9523f3766eb67207ab6c7a`. The [earlier matched benchmark plan](../STATE_OF_THE_ART/MATCHED_BENCHMARK_PLAN.md) lays out the original research question. FPGA resource, power and clock comparisons await implementation at a common target on a separate machine.
