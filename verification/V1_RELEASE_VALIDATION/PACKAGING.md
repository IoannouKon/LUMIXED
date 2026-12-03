# V1 working-tree organization

This directory retains the release evidence published on
`release/v1-validation` at
[`a25e23bb76bc3401ea988ce49b943d720829cb90`](https://github.com/IoannouKon/LUMIXED/tree/a25e23bb76bc3401ea988ce49b943d720829cb90/verification/V1_RELEASE_VALIDATION).
The subsequent `v1-process` cleanup changes documentation and input-file paths.
It does not rerun or replace the recorded experiments.

## Retained inputs

| Original location at `a25e23b` | Location in this working tree |
|---|---|
| `Hardware_Estimation/Rounded_Pipelined_ID8_Sweep/results.csv` | [reused_ppa/source_metrics/Rounded_Pipelined_ID8_Sweep/results.csv](reused_ppa/source_metrics/Rounded_Pipelined_ID8_Sweep/results.csv) |
| `Hardware_Estimation/Rounded_Scaled_ID8_Sweep/results.csv` | [reused_ppa/source_metrics/Rounded_Scaled_ID8_Sweep/results.csv](reused_ppa/source_metrics/Rounded_Scaled_ID8_Sweep/results.csv) |
| `verification/QWEN_RESULTS_GROUP_SCALED/matmul_stage_cycles.csv` | [Performance_Model/data/QWEN_RESULTS_GROUP_SCALED/matmul_stage_cycles.csv](../../Performance_Model/data/QWEN_RESULTS_GROUP_SCALED/matmul_stage_cycles.csv) |
| `verification/QWEN_RESULTS_UNSCALED/matmul_stage_cycles.csv` | [Performance_Model/data/QWEN_RESULTS_UNSCALED/matmul_stage_cycles.csv](../../Performance_Model/data/QWEN_RESULTS_UNSCALED/matmul_stage_cycles.csv) |

All four copies preserve their original bytes. Their adjacent provenance
manifests record source commits, source paths, SHA256 hashes and Git blob IDs.
Only the lookup path changes in `ppa_audit.py` and `Performance_Model/Model.py`.
The large original archives remain accessible through the
[research index](../../docs/research-index.md).

## Organization checks

[organization_check.json](organization_check.json) records checks performed for
this cleanup:

- All thirteen production Scala files match the release candidate exactly.
- Original release files other than the two edited documentation/audit files
  and refreshed artifact manifest retain their exact bytes, including logs,
  test vectors, numerical results, RTL equivalence and PPA records.
- Four moved CSVs match their pinned source blobs; all 240 parsed calibration
  records and complete FP32 prediction dictionaries are unchanged. Two legacy
  INT16/FP16 examples also preserve their prediction dictionaries.
- The relocated PPA CSVs select the same two B8/RF4/YS4/ID8 release rows.
- Relative Markdown links resolve; changed Python files parse; Git's whitespace
  check passes. The artifact manifest covers the current evidence package.

These are source, path and data-integrity checks. There were **no new Verilator
or Vivado runs**, no numerical-reference change, and no model refit. The full
prepared-host `finalize.py` command was not rerun in this organization workspace.

## Historical provenance

`source_manifest.json`, `finalization_verification.json`, `commands.json`,
`ppa_compatibility.json` and the original validation report still describe the
earlier executed checks. Their commit IDs and original archive paths are
intentional historical records. The copied CSV provenance maps those paths to
their new locations; it does not assert a new RTL or PPA execution.

`artifact_manifest.json` is refreshed for this package, including the changed
path lookup, updated finalization documentation and new provenance files.
`finalize.py` does not regenerate that manifest automatically. Its external
prepared-host dependencies remain as documented in [FINALIZATION.md](FINALIZATION.md).

Removing archive directories from the working tree preserves Git history and
the research branches. It does not reduce the size of a full historical clone.


For v1.0.1 the raw AMD/Xilinx timing reports are retained at the frozen
[v1.0.0 evidence tree](https://github.com/IoannouKon/LUMIXED/tree/7b4c868c6567bc67ab4b83c76dde5b180e172bfb/verification/V1_RELEASE_VALIDATION/reused_ppa).
The patch keeps timing summaries and the original report hashes in
[`ppa_compatibility.json`](ppa_compatibility.json). Historical evidence
manifests record the original package. The current artifact manifest reflects
the files shipped here.
