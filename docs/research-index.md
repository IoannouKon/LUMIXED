# LUMIXED V1 research index

This index covers the thirteen pinned investigation entries: frozen production
and twelve research branches. The release validation is listed separately.
Branch names describe the work; the full commit IDs below identify the evidence.
Links deliberately point to those commits rather than moving branch heads.

## Production and release

- **Frozen production architecture** — `main` at
  `13c701bce0dc2e45fd0dba9877b65ab35b2beae8`.
  [src/main/scala/](https://github.com/IoannouKon/LUMIXED/tree/13c701bce0dc2e45fd0dba9877b65ab35b2beae8/src/main/scala)
  is the reference RTL for the research inventory.
- **Release validation and finalization repair** — `release/v1-validation` at
  `a25e23bb76bc3401ea988ce49b943d720829cb90`.
  [verification/V1_RELEASE_VALIDATION/README.md](https://github.com/IoannouKon/LUMIXED/blob/a25e23bb76bc3401ea988ce49b943d720829cb90/verification/V1_RELEASE_VALIDATION/README.md)
  records the unsupported-configuration guard and small functional validation;
  [FINALIZATION.md](https://github.com/IoannouKon/LUMIXED/blob/a25e23bb76bc3401ea988ce49b943d720829cb90/verification/V1_RELEASE_VALIDATION/FINALIZATION.md)
  explains prepared-host packaging without rerunning experiments.

## Research campaigns

1. **Numerical accuracy** — `research/rounded-accuracy-publication`\
   Commit: `3070f34481f0bc792a62cdf9cbdd71f9bfcd91bd`\
   [verification/ROUNDED_NUMERICAL_ACCURACY/REPORT.md](https://github.com/IoannouKon/LUMIXED/blob/3070f34481f0bc792a62cdf9cbdd71f9bfcd91bd/verification/ROUNDED_NUMERICAL_ACCURACY/REPORT.md)
   separates arithmetic replay correctness from numerical error, including
   captured-input cases, cancellation and intermediate-overflow failures.

2. **Rocket cycle validation** — `research/publication-cycle-validation`\
   Commit: `37476491457ee409fb7570ccdb93e7064c2d088b`\
   [verification/PUBLICATION_CYCLE_VALIDATION/README.md](https://github.com/IoannouKon/LUMIXED/blob/37476491457ee409fb7570ccdb93e7064c2d088b/verification/PUBLICATION_CYCLE_VALIDATION/README.md)
   provides the four-geometry rounded campaign, stage counters, exact/rounded
   controls and simulation-to-hardware compatibility records.

3. **DMA source-ID capacity** — `research/id16-publication-evaluation`\
   Commit: `a13be828774a817b403499b886a669a2a729bc31`\
   [verification/ID16_PUBLICATION_EVALUATION/REPORT.md](https://github.com/IoannouKon/LUMIXED/blob/a13be828774a817b403499b886a669a2a729bc31/verification/ID16_PUBLICATION_EVALUATION/REPORT.md)
   includes both improvements and regressions with ID16. Reserved IDs, buffered
   responses and genuinely outstanding transactions are different quantities.

4. **Literature and novelty investigation** — `research/sota-lut-accelerators`\
   Commit: `53521caca82ebaf83cf8df5c724cd1f83dbacea0`\
   [research/STATE_OF_THE_ART/EXECUTIVE_SUMMARY.md](https://github.com/IoannouKon/LUMIXED/blob/53521caca82ebaf83cf8df5c724cd1f83dbacea0/research/STATE_OF_THE_ART/EXECUTIVE_SUMMARY.md)
   indexes architectural comparisons and original sources. Its historical
   recommendations predate later completed comparison campaigns.

5. **Original KU Leuven comparison** — `research/ku-leuven-matched-benchmark`\
   Commit: `2b59d00abfb51576396cd8d90342f7f7d4d521ea`\
   [research/KU_LEUVEN_MATCHED_BENCHMARK/RESULTS.md](https://github.com/IoannouKon/LUMIXED/blob/2b59d00abfb51576396cd8d90342f7f7d4d521ea/research/KU_LEUVEN_MATCHED_BENCHMARK/RESULTS.md)
   reports ternary R=1/R=4 comparisons. Original LUMIXED geometries lose at R=1;
   native interfaces differ and the FP32 operands are restricted dyadic inputs.

6. **Single-row configuration study** — `research/ku-leuven-r1-optimization`\
   Commit: `6ace1ce03aa2b4bd706e36f25d39a846632e1c32`\
   [research/KU_LEUVEN_R1_OPTIMIZATION/REPORT.md](https://github.com/IoannouKon/LUMIXED/blob/6ace1ce03aa2b4bd706e36f25d39a846632e1c32/research/KU_LEUVEN_R1_OPTIMIZATION/REPORT.md)
   evaluates YS1 lane redistribution using unchanged production RTL. The cycle
   improvements do not establish FPGA resource costs for these configurations.

7. **KU Leuven parameter sweep** — `research/ku-leuven-configuration-sweep`\
   Commit: `f8b9c1da9118648aa908480272147b6bd48098ea`\
   [research/KU_LEUVEN_CONFIGURATION_SWEEP/REPORT.md](https://github.com/IoannouKon/LUMIXED/blob/f8b9c1da9118648aa908480272147b6bd48098ea/research/KU_LEUVEN_CONFIGURATION_SWEEP/REPORT.md)
   finds identical weighted cycles within each tested issue-width class.
   Larger lookup groups were not accompanied by new Vivado implementations.

8. **Gemmini W8 comparison** — `research/gemmini-publication-validation`\
   Commit: `92490c3bb43d6e4f1b830740bd5a4f73ceff13c9`\
   [verification/GEMMINI_PUBLICATION_VALIDATION/RESULTS.md](https://github.com/IoannouKon/LUMIXED/blob/92490c3bb43d6e4f1b830740bd5a4f73ceff13c9/verification/GEMMINI_PUBLICATION_VALIDATION/RESULTS.md)
   records complete FP32/W8 GEMMs for both array sizes and ID settings.
   Gemmini's W8 cycle advantage is retained in the comparison record.

9. **Precision-specialized Gemmini comparison — COMPLETE** —
   `research/gemmini-mixed-precision-evaluation`\
   Commit: `bedba92212f591606d57e1ecf3c15521b18448cc`\
   [verification/GEMMINI_MIXED_PRECISION_EVALUATION/FINAL_SUMMARY.md](https://github.com/IoannouKon/LUMIXED/blob/bedba92212f591606d57e1ecf3c15521b18448cc/verification/GEMMINI_MIXED_PRECISION_EVALUATION/FINAL_SUMMARY.md)
   contains completed signed W4/W2 arithmetic, GEMM and routed-hardware
   evaluation alongside W8. Results include LUMIXED wins and losses; the packed
   companion SRAMs retain the original logical scratchpad namespace.

10. **Scaling-lane sensitivity** — `research/group-scale-lane-evaluation`\
    Commit: `8d8616fd75802c56aaa75e881b008b1ac00e19bc`\
    [verification/GROUP_SCALE_LANE_EVALUATION/REPORT.md](https://github.com/IoannouKon/LUMIXED/blob/8d8616fd75802c56aaa75e881b008b1ac00e19bc/verification/GROUP_SCALE_LANE_EVALUATION/REPORT.md)
    compares one, two and four lanes. One lane penalizes W8 substantially;
    reduced-lane FPGA costs were not measured in this campaign.

11. **Routed hardware evaluation** — `research/final-vivado-evaluation`\
    Commit: `41f9ca366700c0a336aa4e756e9b21130667910c`\
    [Hardware_Estimation/JSA_FINAL_EVALUATION/FINAL_SUMMARY.md](https://github.com/IoannouKon/LUMIXED/blob/41f9ca366700c0a336aa4e756e9b21130667910c/Hardware_Estimation/JSA_FINAL_EVALUATION/FINAL_SUMMARY.md)
    covers routed resources, timing and vectorless power. The tested unpipelined
    KU FP32 setup failure remains visible. Later Gemmini low-bit points are in
    campaign 9; reused W8 points must not be counted twice.

12. **Finalized performance estimator** — `research/performance-model-v1-finalization`\
    Commit: `7a2c79b363dd70eed98f2bd00c5d48e4057d5f14`\
    [Performance_Model/validation_v1/REPORT.md](https://github.com/IoannouKon/LUMIXED/blob/7a2c79b363dd70eed98f2bd00c5d48e4057d5f14/Performance_Model/validation_v1/REPORT.md)
    provides audited measurements, holdouts and support coverage. Poor
    unseen-configuration generalization limits the model's use. This research
    implementation is distinct from the historical model shipped on main.

## Reading the evidence

The common five Qwen-shaped projections form a weighted projection estimate,
not an end-to-end inference execution. Captured native inputs and synthetic
operands are identified in their campaign reports. Compare matching precision,
arithmetic mode, geometry and measurement boundaries. Controller cycles are
distinct from invocation cycles; Rocket and direct TileLink memory service
are distinct environments. Overlapping weight-load and selection counters
must not be added. Setup-derived frequency and vectorless estimated power are
not measured board frequency or energy. Reused cases remain reused evidence.

## Historical paths retained by commit

The following paths were removed from the streamlined working tree. Their
original contents remain available at release commit
`a25e23bb76bc3401ea988ce49b943d720829cb90`:

| Original path | Archived role |
|---|---|
| [Gemmini_Edited/](https://github.com/IoannouKon/LUMIXED/tree/a25e23bb76bc3401ea988ce49b943d720829cb90/Gemmini_Edited) | Earlier W8 comparison port, patch and upstream attribution |
| [Hardware_Estimation/](https://github.com/IoannouKon/LUMIXED/tree/a25e23bb76bc3401ea988ce49b943d720829cb90/Hardware_Estimation) | Earlier synthesis and implementation archives |
| [verification/QWEN_RESULTS_GROUP_SCALED/](https://github.com/IoannouKon/LUMIXED/tree/a25e23bb76bc3401ea988ce49b943d720829cb90/verification/QWEN_RESULTS_GROUP_SCALED) | Historical exact group-scaled benchmark |
| [verification/QWEN_RESULTS_UNSCALED/](https://github.com/IoannouKon/LUMIXED/tree/a25e23bb76bc3401ea988ce49b943d720829cb90/verification/QWEN_RESULTS_UNSCALED) | Historical exact unscaled benchmark |
| [verification/GEMMINI_EDITED_QWEN_W8/](https://github.com/IoannouKon/LUMIXED/tree/a25e23bb76bc3401ea988ce49b943d720829cb90/verification/GEMMINI_EDITED_QWEN_W8) | Earlier W8 comparison results and provenance |

These links preserve history; use the campaign pins above for the completed
V1 investigations. Repository organization does not change experimental results.
