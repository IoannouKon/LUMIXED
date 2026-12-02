# Gemmini publication validation

**20/20 full GEMMs PASS; 131,072/131,072 outputs match independent tiled FP32 arithmetic. Status: COMPLETE.**

No missing configuration is extrapolated. All primary cycles are freshly measured in Verilator; historical firmware is replayed byte-for-byte, not historical cycle values. Large original logs, firmware, fixtures and output bytes remain outside Git under `raw/` with checksums.

## Fixed configurations and numerical contract

Edited Gemmini upstream 8c3f9923a44a2fe2c7930587be297d6d4f8c09ca plus the 16 archived edited sources. Four points: arrays 4×4/8×8 × ID8/ID16; WS only, SP32 KiB, ACC4 KiB, 64-bit DMA, maximum 64-byte transactions, acc_read_small_width=false, has_dw_convs=false, no scales/bias/nonlinear functions. Only array size and IDs vary. ID8 follows the archived baseline-compatible family; ID16 deliberately retains the same other settings.

All activations/outputs FP32 and weights signed INT8. The PE rounds multiplication to FP32 RNE, then adds in FP32 RNE; DIM-wide tile partials retire into FP32 accumulator memory. This differs from LUMIXED bank-fragment rounding and exact accumulation. The fixtures are synthetic dyadic values q/4096, |q|≤4096. DIM≤8 proves each PE product and tile sum is exactly representable. Independent integer arithmetic then RNE-rounds every ascending-K tile accumulator addition; all output bits must match. Also report differences versus the single-rounded mathematical dot product. This specialization is asserted and is not a general arbitrary-distribution FP32 model. No LLM inference-quality claims.

The same numerical X/W8 values are verified against every relevant ID8 and ID16 rounded publication row. Gemmini weights are row-major; LUMIXED weights are column-major. ELF symbols are extracted independently to prove the replayed program contains those bytes. Both ID variants of an array use identical firmware and inputs, avoiding host-layout changes within the DMA comparison. Embedded HTIF soft-float runtime is restored with the archived self-contained firmware; the old missing /tmp link-time runtime is not silently replaced or ABI-converted.

## Measurement and dependency limits

Both suites use Rocket/Chipyard SimDRAM mm_magic, no +dramsim. Gemmini 64-bit DMA supports 64-byte transactions and separate read/write ID pools; LUMIXED has one shared pool. Equal ID labels do not imply equal concurrency. LUMIXED request sizes/arbiter are architectural differences, not modified to force parity.

Gemmini invocation uses rdcycle around setup, accelerator loop commands and final fence; setup is also recorded. Controller-active is the union of seven exclusive load/store/execute busy combinations. execute_active and derived busy counters overlap and must not be added. LUMIXED total is its FSM load_x + generate_brams + load_w_and_select + store_o and excludes host invocation. These boundaries are reported, not asserted identical. No physical speedup is inferred from cycle ratios without matching clocks.

The available base generator JAR differs from the publication dependency SHA. Its actual hash was checked against archived PPA provenance; all edited Gemmini and frozen LUMIXED classes were recompiled with the recorded Scala/Chisel plugin. Tapeout, Scala, Verilator and GCC dependency hashes are checked. Configuration/memory-model labels match, but full dependency binary identity with publication LUMIXED simulations is NOT established. The host C++ compiler is GCC 13.2.0 here versus 15.3.0 in the publication dependency manifest; actual tool paths, versions and hashes are preserved in host_tool_versions.json. See classpath_qualification.json and dependency_manifest.json; this limitation remains on cross-accelerator ratios. No compatible historical cycle reuse is claimed.

## Weighted 196-projection estimates

28 Q + 56 KV + 28 O + 56 Gate/Up + 28 Down. R=4 throughout. Attention, RoPE, normalization, activation and vocabulary head excluded.

| Gemmini | Controller-active cycles | Invocation cycles | Setup cycles |
|---|---:|---:|---:|
| gemmini_4x4_id8 | 163,450,504 | 163,496,984 | 12,320 |
| gemmini_4x4_id16 | 163,439,752 | 163,487,884 | 12,320 |
| gemmini_8x8_id8 | 85,727,488 | 85,776,236 | 12,320 |
| gemmini_8x8_id16 | 80,097,024 | 80,147,088 | 12,320 |

## Equal-precision unscaled W8 comparison

Ratio = Gemmini controller-active / LUMIXED controller-active. Above 1 means fewer LUMIXED cycles within the documented, different boundaries. Cross-precision ratios are in a separate CSV and do not establish equal-quality performance. Scaled LUMIXED records are preserved as context in lumixed_publication_projection_cycles.csv, but no scale-OFF Gemmini equivalence is claimed.

| LUMIXED | Gemmini | Ratio |
|---|---|---:|
| B4/RF4/YS4/ID8 | gemmini_4x4_id8 | 0.3479 |
| B4/RF4/YS4/ID8 | gemmini_8x8_id8 | 0.1824 |
| B8/RF4/YS4/ID8 | gemmini_4x4_id8 | 0.5561 |
| B8/RF4/YS4/ID8 | gemmini_8x8_id8 | 0.2917 |
| B8/RF8/YS2/ID8 | gemmini_4x4_id8 | 0.4594 |
| B8/RF8/YS2/ID8 | gemmini_8x8_id8 | 0.2410 |
| B16/RF4/YS2/ID8 | gemmini_4x4_id8 | 0.4383 |
| B16/RF4/YS2/ID8 | gemmini_8x8_id8 | 0.2299 |
| B8/RF4/YS4/ID16 | gemmini_4x4_id16 | 0.5556 |
| B8/RF4/YS4/ID16 | gemmini_8x8_id16 | 0.2723 |
| B8/RF8/YS2/ID16 | gemmini_4x4_id16 | 0.3706 |
| B8/RF8/YS2/ID16 | gemmini_8x8_id16 | 0.1816 |

## PPA compatibility

ID8 configurations preserve baseline-compatible parameters and archived edited source bytes. Normalized top checks are recorded where local archived RTL exists. No Vivado was run. Existing ID8 U250 results are bare-core OOC reports with boundary hold failures, not clock closure. ID16 changes queues and has no matched PPA in this configuration family; old ID16 results cannot be transferred silently. See cycle_ppa_compatibility.csv.

## Reproduction

```bash
cd /var/tmp/lumixed-jsa-finalization-20261201/lumixed/verification/GEMMINI_PUBLICATION_VALIDATION
bash run_all.sh start  # detached, resumes validated cases
bash run_all.sh status  # only when requested
/home/kioannou/chipyard_1.13.0/.conda-env/bin/python finalize.py --package
```

Raw archive and checksum paths are recorded in raw_archive.json after packaging. Required tool/JAR hashes, source revisions, configurations, commands and complete inputs accompany the evidence. Run preparation in a fresh workspace and provide the pinned Chipyard submodules and recorded generator dependencies; cached artifacts are never assumed interchangeable. No commit/push/merge is automatic.

## Failures and missing cases

{
  "missing": [],
  "failures": []
}

## Reviewed publication conclusions

**Equal-precision W8:** Gemmini has fewer controller-active cycles in all 12 aggregate comparisons and all 60 individual-GEMM comparisons. LUMIXED does not demonstrate a W8 cycle lead here. Its best aggregate geometry is B8/RF4/YS4; its W8 total is 293,939,296 cycles at ID8 and 294,143,388 at ID16.

**Cross-precision only:** LUMIXED W4/W2 has fewer cycles in 17/24 aggregate comparisons against Gemmini W8. All tested points beat the 4×4 Gemmini W8 cycle count. Against 8×8 W8, B8/RF4/YS4 wins with W4 and W2 at both ID counts; B16/RF4/YS2 ID8 also wins with W2. Other tested points lose. These are different quantized weights and arithmetic workloads, not equal-quality W8 accelerator speedups.

| LUMIXED B8/RF4/YS4 | Gemmini reference | W8 ratio | W4 ratio* | W2 ratio* |
|---|---|---:|---:|---:|
| ID8 | 4×4, ID8 | 0.556× | 2.309× | 2.848× |
| ID8 | 8×8, ID8 | 0.292× | 1.211× | 1.494× |
| ID16 | 4×4, ID16 | 0.556× | 2.400× | 2.862× |
| ID16 | 8×8, ID16 | 0.272× | 1.176× | 1.402× |

Ratio = Gemmini controller-active / LUMIXED controller-active; above 1 favors LUMIXED cycles. *W4/W2 columns are cross-precision. Firmware boundaries, memory concurrency and dependency qualifications above remain applicable.

**DMA sensitivity:** Gemmini ID16 reduces weighted active cycles by 0.00658% on 4×4 and 6.56786% on 8×8. This does not imply the same sensitivity in LUMIXED, which has a shared DMA pool.

**Hardware tradeoff:** Archived rounded scaling-OFF LUMIXED ID8 points use zero DSPs versus 169/224 for Gemmini 4×4/8×8. That is a DSP-use advantage, not a universal LUT, BRAM, power or energy advantage. LUMIXED PPA uses a registered context while Gemmini uses a bare OOC core. Do not rank their vectorless power or derive a fair energy winner from those different boundaries.

**PPA compatibility:** Both freshly simulated ID8 Gemmini configurations match all 134 reachable archived core RTL modules (including the four SRAM definitions inside the shared memory file) after removing comments/whitespace and the source-root prefix in assertion diagnostics only. This is a strong structural check, not formal equivalence. The ID16 configurations change queue/tracker geometry and have no matching PPA in this family; older ID16 PPA with different acc_read_small_width/has_dw_convs must not be reused.

**Timing qualification:** Both archived Gemmini ID8 designs routed, but global hold failed; 4×4 also narrowly missed 50 MHz setup, while 8×8 passed internal setup/hold. The archived setup-based 49.873/50.615 MHz values are not fully verified usable clocks. No physical speedup or energy advantage is established by the cycle comparison.

**Independent final audit:** 20/20 payloads, firmware/operand/model hashes, simulator exits, guards, raw counters and weighted totals were rechecked. All 131,072 output words were recomputed against the independent intended tiled FP32 arithmetic with zero mismatches. Mathematical single-round accuracy is separate; cancellation-sensitive ULP/relative-error cases are preserved in numerical_validation.csv and publication_review.json. No additional simulator or Vivado process was launched for this review.
