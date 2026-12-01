# Rounded versus exact cycle root cause

## Controlled evidence

The 15 same-source unscaled TileLink pairs add exactly one controller cycle per K window when ROUNDED_ACCUMULATION is enabled. The 18 scaled full-YS pairs have identical stage and total counters across W8/W4/W2 and G32/G64/G128. All controlled outputs match the bounded exact dyadic reference; this is not a general numerical-equivalence claim.

The Rocket control uses one identical ELF and dependency generator: exact 1033 versus rounded 1035 active cycles for K64, two windows. Load/generation/store counts match. A full Q-shaped matched pair additionally gives exact 1,406,832, rounded 1,408,713, delta +1,881; 32 K windows. Full stage deltas are in rocket_full_shape_control.json and exact_vs_rounded_cycles.csv.

## RTL mechanism and waveform

Unscaled rounded mode registers the RNE subtotal and matching column/first/row/window-last tags. roundedPending is delayed one clock after selectionValid(3). The controller finishes a window on roundedPending && roundedWindowLast, whereas exact mode finishes on selectionWindowLast. The extra retirement stage is overlapped while issuing contributions, but the final window drain must complete before changing the K window or exposing output to DMA.

The separate select_accumulate counter counts the union of live selection stages, including roundedPending. Its increase can exceed the total-state increase because isolated pipeline bursts also acquire a tail. Never add load_w and select_accumulate to obtain total; they overlap. waveform_window_events.csv and raw/controlled/*/controller.vcd show actual state, last-stage valid, pending and K-window transitions. The timing plot is in clock cycles, not a physical FPGA frequency measurement.

For the full-Q Rocket pair, read-only controller traces exactly reproduce both previous totals. TestDriver ticks at twice the accelerator frequency; every even/odd sample pair is checked for identical fields before retaining one sample per accelerator cycle. The combined load/select state expands by 1,878 cycles: 32 extra final-drain cycles plus 1,846 additional cycles with the selected weight buffer not ready and outstanding DMA requests. The number of selection issues and DMA responses is unchanged. Load-X decreases by one and output storage increases by four, giving the total delta of 1,881. At K=0 the combined-state delta is one cycle; at K=160 it is 689 (one drain plus 688 buffer-wait cycles). Later request/response phases therefore amplify or sometimes hide the intrinsic tail. The trace localizes the amplification to DMA/buffer waiting; it does not uniquely attribute that waiting to a particular interconnect arbiter. Host serial-TileLink traffic is observable and phase-dependent, but its transaction count alone does not establish causality. rocket_timing_trace_by_window.csv and rocket_timing_trace_analysis.json preserve the complete decomposition. No random DRAM latency is involved: these commands omit +dramsim and use the mm_magic_t functional-memory implementation.

Full-parallel group scaling keeps the existing scale-read/retirement register boundaries. Fragment conversion/FMA changes the arithmetic payload and output storage width; it does not add a schedule stage in these configurations. This conclusion is scoped to GROUP_SCALE_YS=YS and the tested dense options, not every optional implementation.

The complete Rocket sweep also identified ten memory-boundary-sensitive numerical output sets, all scaled W8/YS2. Full fragment-operand multisets match the accelerator-only archive while retirement order differs; actual-order arithmetic replay passes. See NUMERICAL_BOUNDARY_NOTE.md before interpreting numerical comparisons.

## Historical 11-case mismatch

All 11 historical Rocket totals differ despite matching operand/reference and harness hashes. B8/RF4/YS4 W8 totals are 298,512,872 exact and 293,939,296 rounded: a cross-build difference of -1.53%, not an isolated rounding speedup.

For the Q projection alone, archived exact is 1,448,502 cycles and fresh matched exact is 1,406,832: a build/environment difference of -41,670 cycles while retaining exact accumulation. Fresh rounded is 1,408,713. The historical -39,789-cycle difference therefore decomposes into -41,670 cross-build cycles plus +1,881 matched rounding cycles. This quantifies the confounding effect without identifying which individual historical build change caused it.

The exact archive is revision 9673f0b; rounded source is 19e3ea2/a6c2459, identical to standalone 13c701b. Six previously listed Scala hashes differ and a scale-multiplier source was added. Full generator JAR hashes differ. All 11 ELF hashes differ; link commands use different compiler/runtime installations and the rounded command explicitly includes a soft-libgcc archive. The C harness hash and rv64imac/LP64 flags match. Both run with +loadmem and without +dramsim. Byte-identical dependent classes, executable load images and historical runtime libraries cannot be established from the archived metadata alone.

The archived exact builder overlays configuration classes onto a prebuilt production JAR; it does not rebuild or validate production class bytes against its recorded Scala source hashes. Stale production classes therefore cannot be ruled out from the surviving provenance, but stale RTL is not proven. Different ELF hashes may also include non-loadable metadata; the original exact ELF is unavailable for segment-level comparison.

Therefore the historical negative delta cannot be uniquely assigned to rounding, source refactors, program layout or dependency/memory context. The matched experiments establish the intrinsic drain cost, and the new publication sweep supplies a single rounded build/environment. Historical results remain preserved and are not relabeled as same-build exact-versus-rounded data. No RTL defect was identified and no production RTL was changed.
