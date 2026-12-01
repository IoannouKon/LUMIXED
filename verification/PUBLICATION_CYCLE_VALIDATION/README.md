# Publication cycle validation

Complete Rocket matrix: **120/120**; reused matched evidence: **11**, newly executed: **109**. All guards/simulator exits and independent rounded retirement arithmetic checks passed. Of 120 Rocket output hashes, 110 match the accelerator-only archive. Ten scaled-W8/YS2 cases differ because the same fragment operands retire in different orders under the different memory timing. Complete operand-multiset equality and zero actual-order replay mismatches were verified; this is order-sensitive FP32 arithmetic, not a claim of invariant outputs across memory models. rounded_output_identity.csv, cross_boundary_numerical_comparison.csv and NUMERICAL_BOUNDARY_NOTE.md retain the findings. Numerical deviation from exact accumulation is reported separately; numerical evidence preserves all 280 stress-test NaNs and cancellation failures in the [compact accuracy branch](https://github.com/IoannouKon/LUMIXED/tree/research/rounded-accuracy-publication/verification/ROUNDED_NUMERICAL_ACCURACY).

Start with ROOT_CAUSE.md, CONFIGURATION_COMPARISON.md and PUBLICATION_TABLES.md. Rounded unscaled mode has an extra subtotal/drain stage; full-YS scaled mode showed cycle parity in controlled tests. Historical cross-revision negative differences are not evidence of an intrinsic rounding speedup.

The 120 projection error references reuse the original Python exact expected.bin bytes, previously corroborated byte-for-byte by the archived exact RTL outputs. No new 120-case exact campaign was run. Separately, this cycle investigation executed new exact counterparts for 33 small TileLink control pairs and two Rocket control pairs; the full-Q exact Rocket output also matched its archived mathematical reference. These new controls do not change the historical numerical archive's reference-provenance statements.

## Tables and scope

- rounded_publication_cycles.csv: all 120 Rocket hardware-counter records, outputs/input/firmware/simulator hashes and numerical diagnostics.
- weighted_projection_cycles.csv: 24 complete 196-call projection estimates.
- exact_vs_rounded_cycles.csv: controlled same-source pairs with explicit memory boundary.
- cycle_ppa_compatibility.csv: eight configurations and their PPA identity checks.
- rounded_tilelink_cycles.csv / weighted_tilelink_cycles.csv: 120 supplementary fixed-six-cycle TileLink cases, **not substituted for Rocket cycles**.
- historical_rocket_cycle_comparison.csv / historical_*identity*.json: the original 11 cross-build comparisons.
- figures/: publication PDF/SVG/PNG; waveform_window_events.csv links the drain explanation to actual VCD transitions. rocket_timing_trace_by_window.csv and rocket_timing_trace_analysis.json decompose the independently reproduced full-Q difference.
- configurations/, fixtures/, *_manifest.json and source_comparison.json: source/configuration/testbench provenance.
- REPRODUCTION_COMMANDS.json: actual commands with expandable environment-root placeholders. operand_identity.csv verifies shared activation/weight bytes across all geometries and scaling modes, and shared scale bytes across scaled geometries.
- raw_evidence_index.csv / raw_evidence.sha256: separately stored large raw evidence. Compiled models, ELFs and caches are excluded from Git. Original RISC-V test images and exact reference bytes are retained only in the separate local raw archive; firmware_evidence_manifest.json records their hashes, original compile commands and configurations. These embedded test images contain the actual operand bytes and preserve host-layout effects on memory traffic.

The original 1.435-GiB numerical archive and branch 1755773a remain local and unchanged. New raw cycle evidence is separately archived; no previous result was overwritten. No production RTL, main branch or Vivado job was changed.

## Reproduction

Use a Chipyard 1.15.0-compatible workspace and the recorded Scala2.13.16/Chisel6.7.0/firtool1.75.0/Verilator5.022 dependencies. Set CHIPYARD_ROOT to that checkout and ACCURACY_ROOT to the separately restored numerical archive/workspace. Original source and compiled artifact hashes are recorded; binaries/toolchains are not distributed. Rebuild frozen generator/model and firmware dependencies when caches are absent before running the sweep.

From this directory, export CHIPYARD_ROOT and ACCURACY_ROOT, then use the prepared conda Python. SOTA_ROOT is required only when regenerating the historical-source audit.

```bash
    python build_control.py
    python cycle_run.py --controlled
    python build_scaled_control.py
    python run_scaled_control.py
    python rocket_control.py
    python rocket_full_shape_control.py
    python rocket_timing_trace.py
    python analyze_rocket_timing.py
    python rocket_sweep.py --worker A
    python rocket_sweep.py --worker B
    python compare_retirement_boundaries.py
    python finalize_cycle.py --archive /path/outside/repository/raw-evidence.tar.gz
    python review_publication.py --archive /path/outside/repository/raw-evidence.tar.gz
```

The two sweep workers own disjoint geometry sets; completion is determined from validated per-case records. Finalization reconstructs tables from those records, checks completeness/hashes/arithmetic, and refuses an incomplete 120-case matrix. Historical helper scripts require the documented external runtime/compiler dependencies; actual commands and source fixtures permit rebuilding rather than silently regenerating different data. Use a fresh run root to preserve existing evidence. The optional fixed-memory supplement is cycle_run.py --sweep.

Firmware and DMA traffic phase can differ across geometries, precisions and scaling modes even with identical operand bytes. The table therefore reports each manifested Rocket execution environment; cross-mode differences are not isolated scaling-overhead measurements. The flag-only paired experiments provide that separate controlled comparison.

The cycle total is load_x + generate_brams + load_w_and_select + store_o. Load-W and selection overlap; do not sum them separately. These are synthetic GEMM projection estimates and controller-active windows, not host invocation, end-to-end model time or equal-quality inference claims.
