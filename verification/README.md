# Verification

The working tree keeps the compact [V1 release validation](V1_RELEASE_VALIDATION/README.md):
source manifests, twelve GEMM results, numerical replay evidence, RTL-equivalence
checks, and reused PPA reports. Its original execution records remain unchanged.

- [Prepared-host finalization prerequisites](V1_RELEASE_VALIDATION/FINALIZATION.md)
- [Repository organization and integrity checks](V1_RELEASE_VALIDATION/PACKAGING.md)
- [Full research and historical archive index](../docs/research-index.md)

The large Rocket, numerical, Gemmini, KU Leuven, and Vivado campaigns are linked
at their source commits. They have not been merged into this release branch.
Small source CSVs needed by the current model and release audit are retained
with provenance; their measurements have not been regenerated.

`run.sh` reruns functional validation on its prepared environment.
`finalize.py` only audits existing prepared evidence and still needs the external
paths listed in `FINALIZATION.md`. Neither is a standalone clean-machine bootstrap.
