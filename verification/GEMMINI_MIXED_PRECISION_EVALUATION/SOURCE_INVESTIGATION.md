# Source investigation and implementation provenance

Pinned upstream Gemmini: `8c3f9923a44a2fe2c7930587be297d6d4f8c09ca`.
Custom FP32/W8 baseline: LUMIXED publication commit `92490c3bb43d6e4f1b830740bd5a4f73ceff13c9`.
Matched U250 flow/evidence: `41f9ca366700c0a336aa4e756e9b21130667910c`.
Frozen production LUMIXED: `13c701bce0dc2e45fd0dba9877b65ab35b2beae8`.

The archived custom path already has parameterized packed-weight move-in commands, byte-count/stride calculations in LoadController/DMA, and BeatMerger unpacking. Its configurations and FPIntMac nevertheless require eight weight bits, its stationary PE registers are 32-bit wires/registers, and scratchpad weights occupy FP32 slots. Existing generic packed-transfer functionality is reused. It is not replaced with a second accelerator.

The W8 arithmetic is already a custom FP32 × signed-INT datapath: exponent/significand decomposition, integer magnitude multiplication, normalization/RNE, then a HardFloat FP32 add. It does not convert integer weights to FP32 for an ordinary FP32 multiply. Upstream Gemmini supplies the systolic WS architecture, scratchpad/accumulator, scheduling, DMA, Rocket interface, counters, HardFloat arithmetic integration and licenses. The mixed FP–INT arithmetic and packed-weight command extensions are our prior modifications.

At the pinned revision and in the current public [upstream configurations](https://github.com/ucb-bar/gemmini/blob/master/src/main/scala/gemmini/GemminiConfigs.scala) and [documentation](https://github.com/ucb-bar/gemmini), we did not find a drop-in equivalent FP32 activation × densely packed signed INT4/INT2 baseline with these semantics. This is a scoped inspection, not a claim that no other research fork exists. Upstream independently parameterizes input/accumulator types; that alone does not supply the requested low-bit mixed floating/integer datapath.

New changes are confined to four isolated Gemmini files: GemminiConfigs.scala, FPIntMac.scala, PE.scala and Scratchpad.scala. Existing generic DMA unpacking is reused with new W_BITS values. W4 uses a genuine 24×4 product; W2 uses sign/zero/shift for −2, −1, 0, +1. Special-value classification is retained, including infinity×zero → NaN. Low-bit stationary registers are W_BITS wide. A narrow companion synchronous SRAM and one-bit row-kind tags preserve the existing scratchpad row namespace and read latency. See ARCHITECTURAL_MODIFICATIONS.md for the explicit physical-memory overhead and residency limitation.

`source/gemmini.patch` is relative to pinned upstream; `source/FPIntMac.scala` also supplies the previously untracked custom module. The authoritative full files and source hashes are supplied. Standard and W8 paths remain in their elaboration branches; normalized emitted W8 module closure checks gate reuse of historical simulation and PPA evidence. Diagnostic source filenames/line numbers and whitespace are the only normalization, not datapath expressions.

No production LUMIXED files or original dirty checkout files are edited. Failed initial harness/build attempts are retained locally and are not counted as primary PASS results.
