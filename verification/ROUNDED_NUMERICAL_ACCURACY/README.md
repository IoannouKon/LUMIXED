# Compact publication edition

This branch publishes reports, complete numerical summaries (including all 280 NaNs and cancellation failures), plots, source/configuration provenance, checksums, analysis scripts and test harnesses. It deliberately omits the 45 raw evidence archives, compiled executables and caches.

The full local archive is preserved in IoannouKon/chipyard commit 1755773a6bdc811c1e8838927483d9b461326ef0 on experiment/rounded-numerical-accuracy: 1,540,549,115 raw-archive bytes. No raw evidence was deleted or altered. COMPACT_PUBLICATION.json inventories the copied files. The archive index/checksums are published so an authorized recipient of those local archives can verify/reconstruct them.

The extraction and full raw-data validation commands below require separately obtaining those raw archives; they cannot run from this compact checkout alone. Source RTL snapshots and numerical references describe the historical investigation, not necessarily this standalone repository's current production RTL. The historical scripts expect a Chipyard workspace; source manifests preserve their exact provenance.

# Rounded accumulation numerical accuracy archive

Branch: experiment/rounded-numerical-accuracy; source revision: 19e3ea2e. Production RTL and existing baseline results are unchanged. Finalization ran no simulations or synthesis and changed no acceptance criteria.

## Results and limitations

The original summary.csv covers 219 completed RTL cases: **120 main**, six native-input, 72 stress, eight direct smoke, two earlier SoC smoke and 11 full-SoC crosschecks. Six later focused root-cause cases are separate in runs/stress_root_cause/ and stress_root_cause/case_metrics.csv: **225 total**.

Main parameters are R4/ID8, FP32 inputs/outputs, B/RF/YS=4/4/4,8/4/4,8/8/2,16/4/2, W8/W4/W2, scaling OFF/deferred ON, and five Qwen-shaped GEMMs. GROUP_SCALE_YS=YS; G32 for W8/W4 and G64 for W2.

Ordered rounded arithmetic replay found zero finite-bit/class mismatches in **141,214,144 updates** in the original 219 cases. This demonstrates the evaluated arithmetic contract, not equivalence to exact accumulation. Synthetic W4/W2 matched exactly; W8 differed. Native-input relative L2 errors were 8.26e-8–3.06e-7.

All **280 unexpected NaNs** are retained, despite finite zero exact references. Four original cancellation cases have relative L2=1; later adversarial tests also fail within small magnitude ranges. Conventional FP32 methods exhibit related failures. Freeze rounded RTL only as optional approximate arithmetic, retaining exact accumulation; do not infer end-to-end inference quality.

Primary runs use unchanged accelerator RTL including controller/DMA/group engine/output SRAM, with ordered fixed-six-cycle TileLink memory. Eleven supplementary unscaled SoC outputs match byte-for-byte. Fragment order can depend on memory timing; native-capture coverage and the bounded dyadic synthetic corpus limit generalization.

## Directory structure

| Path | Contents |
|---|---|
| REPORT.md / PAPER_SECTION.md | Main methods, results and manuscript excerpt |
| STRESS_TEST_ROOT_CAUSE.md | Diagnosis, traces, conventional comparisons and freeze recommendation |
| EXACT_REFERENCE_PROVENANCE.md | Python versus archived exact-RTL reference sources |
| summary.csv / by_*.csv | Original per-case and element-pooled metrics |
| nonfinite_outputs.csv / partial_checks.csv | Nonfinite coordinates and subtotal checks |
| figures/ / FIGURE_CAPTIONS.md | Publication plots in PDF/SVG/600-dpi PNG |
| POLICY.json / SIMULATION_SCOPE.json | Frozen criteria and memory-profile scope |
| source_snapshot/rtl/ / reference_sources/ | Frozen source RTL, oracle and API fixtures |
| *.py / *.cpp | Historical build/run/analysis sources and archive tools |
| stress_root_cause/ | Diagnosis tables/statistics and host reference |
| archives/ | Lossless raw archives, path/content index, exclusions and checksums |
| archive_audit/ | Preflight, reference provenance, reconstruction and consistency checks |

Historical artifact_manifest.json and stress_root_cause/manifest.json describe pre-finalization snapshots, including old binary digests. Original editorial documents are preserved in archive_audit/pre_finalization_docs/. New checks live in archive_audit/; do not overwrite historical manifests.

## References and retained evidence

Main expected.bin values were reused from older datasets and confirmed byte-identical to their archived exact-RTL output.bin values (120/120). Native/stress/focused references use Python arbitrary-precision sums and final FP32 RNE. Supplementary SoC runs use rounded mode. **No new exact-RTL simulation was executed.** See EXACT_REFERENCE_PROVENANCE.md and archive_audit/exact_reference_provenance.csv.

Archives retain inputs, packed weights, FP16 scales, exact references, every output, original retirement.bin.gz byte streams, logs, configuration/hashes, test harnesses, commands, interrupted/setup-failure evidence, and actual generated direct-RTL source closures/observers. Shared payloads are stored once by SHA-256; large files use ordered 16-MiB chunks. No unfavorable result or retirement record is discarded.

Compiled executables/ELFs, objects/libraries, build caches and temporary files are excluded. Redundant combined host outputs reconstruct by concatenating their three individual method files. archives/excluded_files.csv records paths, sizes, hashes and reasons. Required build tools/libraries are not bundled.

## Size and GitHub limits

**45 .tar.gz archives: 1,540,549,115 bytes total (1.541 GB; 1.435 GiB). Largest: 41,518,476 bytes (39.60 MiB).** The index maps 7,897 logical files (1,963,089,605 logical bytes) to 3,197 unique chunks. SHA256SUMS supplies archive checksums.

All archives are below GitHub's 50-MiB warning and 100-MiB hard limit, verified against [GitHub documentation](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github). This remains a substantial repository increase of roughly 1.44 GiB and increases future clone/transfer costs. Individual file sizes do not require Git LFS. No push is authorized by finalization.

## Restore and validate without simulation

Use Linux/WSL from this directory. The prepared executable is Chipyard's .conda-env/bin/python3; compatible Python with requirements-analysis.txt installed supports analysis. Versions: NumPy 2.2.6, Matplotlib 3.10.9; simulation versions are recorded in tool_versions.json.

```bash
PY=/home/kioannou/Projects/chipyard-workspace/chipyard/.conda-env/bin/python3
(cd archives && sha256sum -c SHA256SUMS)
"$PY" package_evidence.py --verify
"$PY" package_evidence.py --extract .
"$PY" review_archive.py --plots
```

Use the extractor, rather than ordinary tar extraction, to restore logical paths from content-addressed members. Matching existing files are accepted; mismatching files are never overwritten. --verify checks archives/chunks; --extract additionally verifies reconstructed whole-file hashes and omits excluded executables.

review_archive.py reads all 225 cases, checks per-case/grouped metrics, 252 host comparisons, NaN classification and source hashes. --plots writes only ignored cache/archive-review/ and asserts all three PNG hashes match. Finalization ran the same checks against a separate extraction in cache/archive_restore_validation/, proving independence from unarchived raw inputs.

## Reproduce one direct RTL run

After extraction, use archived generated RTL without rebuilding Chipyard or executing firmware:

```bash
"$PY" replay_archived_case.py --case runs/main/B8_RF4_YS4_ID8_scaled_W8_Q
# Explicitly compile/run only this one case:
"$PY" replay_archived_case.py --case runs/main/B8_RF4_YS4_ID8_scaled_W8_Q --run
```

The first command only validates/records relocated commands. The optional second requires Verilator 5.022 and C++17; it writes fresh commands/log/trace under ignored cache/isolated-replay/, preserving original evidence. No such simulation was executed during finalization.

Historical per-case build/simulation/host-reference commands retain exact original arguments, including workstation paths. replay_archived_case.py relocates the direct-RTL paths for a different checkout.

Chisel re-elaboration from source additionally requires the Chipyard 19e3ea2e environment, Scala 2.13.16/Chisel 6.7.0 classpaths, firtool 1.75.0 and toolchain dependencies documented in common.py. LUMIXED_FIRTOOL overrides the historical firtool location; restore_sources.py restores frozen source/API fixtures into cache/. Historical full-campaign drivers depend on external compiler/runtime caches and may overwrite their run directories: use a separate workspace/run root for any new campaign. They are retained for provenance, not invoked by archive validation.

Git attributes preserve original CSV CRLF bytes/checksums. Generated SVGs and two frozen RTL snapshot files retain upstream whitespace; no source or plot bytes were normalized to satisfy style checks.
