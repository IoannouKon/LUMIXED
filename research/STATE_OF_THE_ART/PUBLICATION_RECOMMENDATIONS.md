# JSA manuscript recommendations

**Position LUMIXED as a configurable RISC-V FPGA GEMM coprocessor for FP32 × low-bit signed weights, evaluated under DSP and memory constraints.** The current evidence supports a manuscript draft and a focused experimental program. A strong competitive submission needs aligned rounded provenance and a reproducible LUT baseline or narrower claims.

| December target | Essential completion condition | Downscope if blocked |
|---|---|---|
| Week 1 | Freeze commit and all relevant flags. Build experiment manifest. Resolve the Chipyard gitlink and full rounded cycle provenance. Continue numerical work in its existing workstream. | Use exact-cycle evidence with exact label, and report rounded routed PPA as its own result. |
| Week 2 | Produce numerically valid KU Leuven INT core and compare matched ternary vectors. Gate FP32 separately. Establish equal-issue and equal-budget points. | Publish the valid INT subset with an explicit limitation and keep FP32 SOTA comparisons architectural. |
| Week 3 | Run U250 matched shell for selected KU Leuven and LUMIXED cases. Revalidate Gemmini ID8 cycles or add LUMIXED ID16 alongside it and repair Gemmini boundary timing if using matched physical claims. | Keep Gemmini cycle comparisons partial and use resource counts with timing-fail flag. |
| Week 4 | Write results at the verified scope. Freeze figure sources, audit tables and archive manifests. Review originality claims against the closest sources. | Remove aggregate win claims whose experiment remains incomplete. |

Include each GEMM's dimensions and phase accounting, 196-call weighting, device and timing scope, numerical mode, scale size, seeds, tool versions and artifact availability. Separate relative precision speed on the same design from comparisons across quantization formats. Disclose any overlap with prior publications according to the publisher's current instructions. [Journal guide](https://www.sciencedirect.com/journal/journal-of-systems-architecture/publish/guide-for-authors)

Optional work includes full-model inference, board rail measurements for energy claims, equal-quality model quantization, extensive ID16/DMA sensitivity, frequency sweeps, precision-aware scale ablations beyond the primary setting, and the second public ternary baseline. Keep them off the V1 architectural critical path. A workload energy claim makes equivalent activity/rail evidence essential. Full-model speed claims require real end-to-end inference evidence.

Avoid priority claims for LUT multiplication, activation reuse, variable precision, group quantization, FMA, FPGA DSP avoidance or RISC-V attachment. Avoid universal latency superiority, equivalent W2/W8 quality, comparing W2 with ternary as interchangeable encodings, 196-projection results as tokens/s, measured device power from vectorless estimates, and the slack estimate as an achieved frequency. Give W8 losses equal visibility with W4/W2 gains. Use provisional qualifiers wherever a limitation in the [comparison matrix](tables/comparison_validity.csv) remains.
