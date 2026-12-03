# Finalize committed V1 evidence without rerunning experiments

`finalize.py` audits and packages the **previously executed** twelve GEMMs and
archived PPA. It does not elaborate RTL, replay a simulator, invoke Verilator
(including `--version`), or launch Vivado. Do not run `run.sh` for this operation:
that command reruns the functional tests.

## Clean-checkout command on the prepared Cheetara environment

From a clean checkout of `release/v1-validation` containing this fix:

```bash
export LUMIXED_RELEASE_ROOT=/var/tmp/lumixed-v1-release-20261203
/home/kioannou/chipyard_1.13.0/.conda-env/bin/python -B \
  verification/V1_RELEASE_VALIDATION/finalize.py
```

Git and Python 3.10 with its standard library are required. No NumPy, Scala
compiler, simulator build, or implementation run is needed for finalization.
The frozen base commit `13c701bce0dc2e45fd0dba9877b65ab35b2beae8`
and the checkout's `HEAD` must be available locally.

Source and report locations are derived from `common.py`'s own checkout.
`LUMIXED_RELEASE_ROOT` selects **prepared artifacts**, not the source checkout.
Thus a separate clean clone uses its own committed production RTL and writes
reports into its own `verification/V1_RELEASE_VALIDATION/`, while reading the
existing prepared environment. The default artifact root is the path above.
A clean checkout is clean **at invocation**; generated reports may subsequently
modify evidence files. Production RTL must remain clean throughout.

The production comparison is `git diff <frozen-base> HEAD -- src/main/scala`.
Only `SignExtractor.scala` may differ. All committed Scala blob hashes must
match the production files on disk; staged, unstaged or untracked production
changes are rejected. An uncommitted guard edit is neither needed nor accepted.
The source manifest records the audited commit and production subtree ID, so a
later metadata-only evidence commit does not imply a different tested RTL tree.

## Required prepared paths (not supplied by a Git clone alone)

Under `$LUMIXED_RELEASE_ROOT`:

- `raw/probe_*/`: original elaboration/rejection and supported-probe logs.
- `raw/{OffExact,OffRounded,OnExact,OnRounded}/`: the twelve original case
  directories, operands, outputs, retirement traces, replay summaries, metadata
  and Verilator logs. These are read, never reexecuted.
- `cache/rtl/release/<mode>/generated-src/*/gen-collateral/`: existing generated
  core RTL for archive-identity comparisons.
- `cache/sim/<mode>/build.log`: original compiler logs.
- `cache/toolchain/*.jar` and `cache/original/SignExtractor.scala`: hash-checked
  dependencies and original production source. JARs are read, not executed.
- `cache/xdg/llvm-firtool/1.62.1/bin/firtool`: hash-only provenance of the
  original elaboration probes; it is not invoked.
- `original-preservation.json`: the original dirty-workspace preservation
  snapshot. That original workspace must still match this historical snapshot.

Existing fixed provenance/archive dependencies:

- `/var/tmp/lumixed-gemmini-mixed-20261202/cache/toolchain/generator_complete.json`
  and `lumixed/verification/GEMMINI_MIXED_PRECISION_EVALUATION/common.py` under
  that same root. The helper supplies the read-only original-workspace snapshot
  check; its original target is `/home/kioannou/chipyard_1.15.0`.
- `/var/tmp/lumixed-rounded-scaling.3q0lokdm/evidence/cases/` for exact-mode
  synthesis RTL manifests and their referenced generated source files.
- `/home/kioannou/artifacts/lumixed_pipelined_rounded_id8_sweep_20261126/cases/B8_RF4_YS4_ID8_OFF_ROUNDED_PIPELINED/`
  for the rounded-OFF RTL and original routed reports.
- `/var/tmp/lumixed-rounded-scaling.3q0lokdm/rounded_on_ppa_20261127/cases/B8_RF4_YS4_ID8_ON_ROUNDED_FMA/`
  for the rounded-ON RTL and original routed reports.
- `/home/kioannou/chipyard_1.13.0/.conda-env/bin/verilator` and
  `/home/kioannou/.local/opt/firtool-1.75.0/bin/firtool`, read only to verify hashes.

The checked-out repository supplies production/reference sources, existing
measurement summaries, dependency/version metadata and archived PPA CSVs.
On `v1-process`, the two CSV inputs have moved to
`reused_ppa/source_metrics/` within this evidence directory; `ppa_audit.py`
reads those byte-identical copies. See that directory's provenance manifest
and [PACKAGING.md](PACKAGING.md). Historical execution manifests keep their
original paths and commit identities. This relocation was checked without
rerunning the prepared-host finalization command.
Missing primary prepared paths produce an explicit preflight error. Relocating
only `$LUMIXED_RELEASE_ROOT` does not relocate the additional fixed archives or
snapshot target; those must also remain accessible. This is a prepared-host
finalization command, not a self-contained reconstruction from GitHub alone.

## Preservation and verification

Existing compressed test evidence and build logs are checked against the
prepared originals and retained byte-for-byte; they are not recompressed merely
to update timestamps. Numerical results, RTL, logs, configurations and archived
PPA values are preserved. Source/report/checksum manifests are updated as needed. The command inventory
is collected only from prepared `cache/`, `raw/` and `logs/`, excluding historical
command files in any source or verification clone.
`finalization_verification.json` and the accompanying log record the actual
clean committed checkout, command, exit status, preserved measurement hashes
and absence of new simulations/implementations. Historical numerical and
exact-mode PPA limitations remain unchanged.
