# LUMIXED V1 state of the art

**30 November 2026 · JSA research and experiment plan**

LUMIXED has a demonstrated U250 resource advantage when DSP availability matters. Eight rounded implementations pass setup and hold at the 50 MHz constraint. All unscaled points use zero DSPs, and scaled points use 6–10. The compact B8/RF8/YS2 point minimizes LUTs and vectorless dynamic power within each rounded scale mode. B8/RF4/YS4 leads the archived exact-mode ID8 cycle sweep. Gemmini leads at W8, and the W4/W2 cycle advantage over Gemmini W8 compares different numerical formats. The most useful next result is a common-domain U250 comparison with KU Leuven's public ternary core.

The architecture uses an even-multiple table for each activation, with signed odd correction and precision-dependent packing into a fixed banked allocation. FIGLUT is the closest FP–INT system precedent. MxGLUT's FP8 × FP8 mode is the closest scalar product-table precedent. LUMIXED's contribution is the specific bank and window organization together with deferred group-fragment scaling and a reproducible RISC-V integration.

The archive audit confirms 240 exact-mode full GEMMs, 1,572,864 bit-matched outputs and the raw reports for all ten listed U250 cases. The 196-call estimates aggregate synthetic GEMM shapes. The 11 available rounded Rocket cross-checks differ from the earlier exact-cycle archives despite matched operand hashes. Their build revisions differ, so a controlled parity experiment remains open. The rounded PPA and exact cycle evidence appear in separate figures. Omni-LUT extraction is limited to the publisher and institutional records.

## Reports

- [Executive summary and answers to all twelve questions](EXECUTIVE_SUMMARY.md)
- [LUMIXED architecture and mathematical derivation](LUMIXED_ARCHITECTURE.md)
- [Literature review](LITERATURE_REVIEW.md)
- [Architectural comparison](ARCHITECTURAL_COMPARISON.md)
- [Quantitative comparison and provenance](QUANTITATIVE_COMPARISON.md)
- [Novelty and manuscript contributions](NOVELTY_ANALYSIS.md)
- [KU Leuven source review and feasibility](KU_LEUVEN_INVESTIGATION.md)
- [Matched benchmark protocol](MATCHED_BENCHMARK_PLAN.md)
- [Publication recommendations and December milestones](PUBLICATION_RECOMMENDATIONS.md)
- [Source index and audit instructions](sources/SOURCE_INDEX.md)
- [BibTeX bibliography](REFERENCES.bib)

## Data and figures

- [Architectural features](tables/architectural_features.csv) and [numerical formats](tables/numerical_formats.csv)
- [Archived hardware resources](tables/hardware_resources.csv), [performance](tables/performance.csv) and [power](tables/power_and_energy.csv)
- [Scaling deltas](tables/scaling_overhead.csv), [published metrics](tables/literature_metrics.csv) and [comparison validity](tables/comparison_validity.csv)
- [Exact projection cycles](figures/exact_projection_cycles.svg) and [rounded resource–power Pareto points](figures/rounded_resource_power.svg)
- [Reproducible archive audit](sources/audit_archives.py) and [audit results](sources/archive_audit.json)
- [Rounded Rocket cycle evidence](sources/rounded_soc_cycle_subset.csv) and [subset audit script](sources/audit_rounded_cycle_subset.py)
- [KU Leuven build probe](sources/KULeuvenProbe.scala) and [probe evidence](sources/ku_leuven_probe.json)

The local worktree is on research/sota-lut-accelerators. Standalone main and the pinned Chipyard gitlink both resolve to 13c701bce0dc2e45fd0dba9877b65ab35b2beae8. Details and evidence boundaries are recorded in the source index.
