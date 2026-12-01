# Source index and audit trail

## Repository identities

| Source | Observed state |
|---|---|
| [Standalone LUMIXED main](https://github.com/IoannouKon/LUMIXED/tree/13c701bce0dc2e45fd0dba9877b65ab35b2beae8) | Git ls-remote returned 13c701bce0dc2e45fd0dba9877b65ab35b2beae8, the base for the research branch. |
| [Chipyard feature/lumixed-submodule](https://github.com/IoannouKon/chipyard/tree/98ae319a4b25a268451d04446f08f1fd5aba9f28) | Remote branch 98ae319a4b25a268451d04446f08f1fd5aba9f28. GitHub Contents API at the pinned parent SHA gives generators/LUMIXED gitlink 13c701bce0dc2e45fd0dba9877b65ab35b2beae8 with standalone repository URL. |
| [Project page](https://ioannoukon.github.io/lumixed.html) | HTTP 200 on 1 December. Background only. Commit-pinned RTL governs architectural claims. |
| [KU Leuven main](https://github.com/KULeuven-MICAS/ternary-lut-dse/tree/d88efb3eb2e80b254d9523f3766eb67207ab6c7a) | Git ls-remote and clone both returned d88efb3eb2e80b254d9523f3766eb67207ab6c7a. Dependency gitlink 3bfc89bc5dfa8a9d958266d7a772c5d84c264018. See the [build probe evidence](ku_leuven_probe.json). |

## Local data audit

- Full exact data. The two verification directories each have total_cycles.csv, matmul_stage_cycles.csv, logs/provenance.tar.gz and per-geometry evidence.tar.gz files. The weighted totals are recomputed from stage rows. Same commit and JAR were recorded for both scale settings. The archived output/reference payloads and raw result records are checked by the audit script. [Exact benchmark README](../../../verification/README.md) · [Audit JSON](archive_audit.json)
- Rounded OFF source and provenance. Hardware_Estimation/Rounded_Pipelined_ID8_Sweep/reports.tar.gz contains provenance/provenance.json, configuration JSONs, per-geometry smoke_records.json and smoke_cycles.csv, and implementation reports. Its archived smoke inputs and boundaries cannot verify all full-projection cycle pairs. [OFF evidence](../../../Hardware_Estimation/Rounded_Pipelined_ID8_Sweep/README.md)
- Rounded ON source and provenance. Hardware_Estimation/Rounded_Scaled_ID8_Sweep/reports.tar.gz includes the provenance manifest, per-case smoke summary and logs, reference and source/harness snapshots, and raw implementation reports. Its separate suite exercises rounded group arithmetic on directed sizes. [ON evidence](../../../Hardware_Estimation/Rounded_Scaled_ID8_Sweep/README.md)
- Gemmini active/invocation data. Projection aggregation and ID16 details are in projection_estimates.csv, matmul_cycles.csv, build_provenance.json and the archived port patch. The ID8 routing archive has raw report members and source_sha256.json. [Cycle archive](../../../verification/GEMMINI_EDITED_QWEN_W8/README.md) · [ID8 PPA archive](../../../Hardware_Estimation/Gemmini_Baseline_ID8/README.md)
- Replay the printed audit from this worktree with `python research/STATE_OF_THE_ART/sources/audit_archives.py --stdout`. The default run rewrites the five derived audit/CSV outputs under the research directory. It reads the raw evidence through Python standard-library tarfile. No RTL tools are invoked.
- Supplemental rounded Rocket cycle evidence comes from the rounded numerical accuracy experiments. The raw experiment archive is required to replay the subset audit. SIMULATION_SCOPE.json lists the completed cases. The auditor reads runs/soc_crosscheck/<case>/{result.json,configuration.json,simulation.command.json,verilator.raw.log}, validates operand and exact-reference hashes, and emits the raw BENCH_CYCLES marker, per-stage deltas and source SHA256s. Re-run `audit_rounded_cycle_subset.py <path-to-ROUNDED_NUMERICAL_ACCURACY>` with the source archive available. The 120-case primary matrix uses a different memory harness. [Rounded cycle subset](rounded_soc_cycle_subset.csv) · [Audit script](audit_rounded_cycle_subset.py)

## Primary literature and versions

| Work | Publication and version basis | Extraction locators |
|---|---|---|
| FIGLUT | [HPCA 2025](https://doi.org/10.1109/HPCA61900.2025.00085), [10 Mar 2025 v1](https://arxiv.org/abs/2503.06862v1) | §§II-B, III-A–F, IV-A/B, Tables II/IV/V, Figs. 13–17 |
| LUT Tensor Core | [ISCA 2025](https://doi.org/10.1145/3695053.3731057), posted 12 Aug 2024, [28 Jul 2025 v3](https://arxiv.org/abs/2408.06003v3) | Eqs. 2–6, §§3.1–3.3, 4.1–4.6, Table 1 |
| KU Leuven | ISPASS 2026 per author artifact, [28 Apr 2026 v1](https://arxiv.org/abs/2604.25183v1) | §§II–VII, Tables III–V, pinned RTL/tests |
| TeLLMe | [v1 on 22 Apr, v2 on 24 Apr 2025](https://arxiv.org/abs/2504.16266v2), separate from FPGA 2026 version | §§III–IV, Tables III–V, original §IV-A |
| TeLLMe v2 | [FPGA 2026 proceedings](https://doi.org/10.1145/3748173.3779191), [21 Oct 2025 arXiv v2](https://arxiv.org/abs/2510.15926v2) | §§3.2–3.7, §4, Tables 1–4, author artifact |
| MxGLUT | [2 Jul 2026 v1](https://arxiv.org/abs/2607.01607v1), peer-reviewed venue not verified | §§III–V, Algorithm 1, Table III |
| LUT-LLM | [FCCM 2026](https://doi.org/10.1109/FCCM68464.2026.00027), [22 Mar 2026 extended v2](https://arxiv.org/abs/2511.06174v2) after 9 Nov 2025 v1 | §§III–V, Fig. 10–12, Tables II–III, artifact README |
| Omni-LUT | [ISCA 2026](https://doi.org/10.1109/ISCA66397.2026.00037), [NYCU record](https://ir.lib.nycu.edu.tw/handle/11536/194335/full) | Publisher abstract and outline, full metrics and RTL unresolved |
| FIGFLEX | [21 Oct 2026 preprint](https://arxiv.org/abs/2610.30480), peer-reviewed venue not verified | §§II–V, Table II, Fig. 7, synthesis method |
| OASIS | [ISCA 2026](https://doi.org/10.1109/ISCA66397.2026.00036), [2 Jun 2026 arXiv v4](https://arxiv.org/abs/2507.23035v4) after 30 Jul 2025 v1 | §§III–V, Tables II–IV, model/ASIC distinction |
| TENET | [17 Sep 2025 v1](https://arxiv.org/abs/2509.13765v1), venue unverified | Sparse core, FPGA/ASIC setting and Table IV |
| TerEffic | [1 May 2025 v2](https://arxiv.org/abs/2502.16473v2), older v1 differs | §§III–V and report boundaries |
| PENSA | [7 Nov 2026 v1](https://arxiv.org/abs/2611.10648v1) | §3, Fig. 3, Appendix C/D and Tables 4–5 |
| LUT-DLA | [HPCA 2025](https://doi.org/10.1109/HPCA61900.2025.00057), [18 Jan 2025 v1](https://arxiv.org/abs/2501.10658v1) | §§III–V, Tables VII–IX |
| PALUTE | [8 Jun 2026 v1, ISLPED 2026 in arXiv metadata](https://arxiv.org/abs/2606.08891v1) | §§2–4 and Fig. 4 |
| T-MAC | [EuroSys 2025 and author artifact](https://github.com/microsoft/T-MAC) | Techniques, SIMD implementation, build instructions |
| Table-Lookup MAC | [FPGA 2024](https://doi.org/10.1145/3626202.3637576) | Soft-logic mapping and DSP-free novelty boundary |
| LUTIC | [IEEE Transactions on Computers 75(7), 2604–2617](https://doi.org/10.1109/TC.2026.3689022), first online 30 Apr 2026 | Accessible abstract and Crossref metadata. Full text and detailed metrics unverified. |
| TFLOP | [ASP-DAC 2026, 233–236](https://doi.org/10.1109/ASP-DAC66049.2026.11420766) | Accessible publisher abstract, product quantization and heterogeneous decode |
| Distributed arithmetic | [Peled and Liu, IEEE TASSP 1974](https://doi.org/10.1109/TASSP.1974.1162619) | Fixed-coefficient table lookup precedent |
| FIGLUT-related disclosure | [EP4787199A1, published 5 Aug 2026](https://patents.google.com/patent/EP4787199A1/en) | Technical descriptions for Figs. 3–7, BCQ and half tables |

The rounded Rocket subset constrains the parity claim. All 11 totals differ across the compared revisions, even with matching operand hashes. Same-revision parity remains an open controlled experiment. Historical OOC timing-failed campaigns are excluded from the latest implementation sweeps.

The LUT-LLM resource values in the CSV come from the labels in Fig. 10. Its LUT percentage is 52.7%, despite the adjacent prose's approximate statement about resource types. The artifact revisions observed at lookup were LUT-LLM 9ee2259d312f9b1119a398d8ff7703154260a417 and TeLLMe v2 6d706edc19e53955a8500b4c374427786d380f97. [LUT-LLM resource figure](https://arxiv.org/html/2511.06174v2/figures/lutlm_die_photo_v4.png) · [LUT-LLM artifact](https://github.com/LUT-FPGA/LUT-LLM/tree/9ee2259d312f9b1119a398d8ff7703154260a417) · [TeLLMe v2 artifact](https://github.com/UCI-CORSA/TeLLMe_FPGA_2026/tree/6d706edc19e53955a8500b4c374427786d380f97)
