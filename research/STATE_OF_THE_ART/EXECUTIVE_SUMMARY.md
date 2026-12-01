# Executive summary

LUMIXED's strongest current result is a timing-clean U250 implementation that runs FP32 activation with runtime signed W8/W4/W2, using zero DSPs without scales and 6–10 DSPs with deferred FP16 scaling. The strongest architectural claim is the way the even-multiple scalar table, fixed bank capacity and precision-dependent windowing work together. FIGLUT already establishes activation-derived LUT reuse, and MxGLUT already establishes scalar mantissa-product tables in its FP8 path.

| Question | Finding |
|---|---|
| 1. What is new? | The V1 candidates are even-multiple tables with odd correction and width-dependent residency on a fixed banked fabric, plus deferred bank-fragment group scaling. Novelty is narrow and should be framed as a specific organization and schedule. |
| 2. Closest work? | FIGLUT is closest overall as a configurable activation-derived FP–INT LUT engine. MxGLUT's FP8 × FP8 path is closest at the scalar product-table level. |
| 3. Where does it win? | Strong observed DSP and FF footprint versus the edited Gemmini results, with qualified wrapper/timing comparability. Lower W gives internal cycle wins. A direct performance or energy win over a published LUT core remains unestablished. |
| 4. Where does it lose? | Both Gemmini arrays use fewer W8 cycles. LUMIXED uses substantial BRAM. Several geometries have higher vectorless dynamic estimates. Specialist FPGA systems execute end-to-end models and provide system metrics outside this evaluation. |
| 5. Best configuration? | B8/RF8/YS2/ID8 for DSP, LUT and vectorless dynamic footprint among the routed rounded points. B8/RF4/YS4/ID8 for fewest weighted exact cycles in every ID8 precision/scaling cell. |
| 6. U250 competitor? | KU Leuven ISPASS 2026 core first. TeLLMe v2 is the strongest available secondary candidate if the public TLMM HLS block fits a comparable interface. |
| 7. Can KU Leuven be fair? | Yes for a common-domain compute comparison after verification. Start INT8 × ternary → INT32. FP32 adds arithmetic-order and controller validation. Its supplied core has an external deterministic feeder. |
| 8. Essential experiments? | Extend the available rounded Rocket subset or use an explicitly matched timing boundary, include numerical evidence from the existing workstream, obtain a matched ternary LUT point, and resolve ID/timing/wrapper differences for any strong Gemmini physical claim. |
| 9. Optional? | Full model, measured board power when omitting energy claims, broad ID16 study, Fmax sweep, a second ternary implementation and a reference Rocket port. |
| 10. Ready for strong JSA manuscript? | Ready for the architecture and methods draft. A stronger competitive results section depends on the comparisons above. |
| 11. Claims to avoid? | First LUT multiplication, first mixed precision, energy advantage from vectorless watts, proven max clock from slack, equivalent signed W2 and ternary, end-to-end tokens/s, or equal model quality across precisions. |
| 12. Positioning? | Reproducible RISC-V/FPGA FP32 × signed low-bit projection coprocessor with flexible precision and a low-DSP implementation. Report both its competitive resource points and its W8 cycle penalty. |

[Quantitative comparison](QUANTITATIVE_COMPARISON.md) · [Novelty](NOVELTY_ANALYSIS.md) · [KU Leuven feasibility](KU_LEUVEN_INVESTIGATION.md) · [Experiment plan](MATCHED_BENCHMARK_PLAN.md)
