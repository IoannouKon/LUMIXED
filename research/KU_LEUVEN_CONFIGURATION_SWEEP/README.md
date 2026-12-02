# KU Leuven configuration optimization

Branch `research/ku-leuven-configuration-sweep`, based on published LUMIXED R=1 results at commit `6ace1ce03aa2b4bd706e36f25d39a846632e1c32`.

Five source-supported configurations are scheduled: (mu,L,J)=(2,4,2),(4,2,2),(4,1,4),(4,4,2),(4,2,4). The first three provide 16 terms/cycle and the last two 32. Each runs R=1/4 on Q (1024x2048), KV (1024x1024), O (2048x1024), GateUp (1024x3072), Down (3072x1024): **50 projection cases**, in addition to adapter-validation cases.

Pinned upstream: `d88efb3eb2e80b254d9523f3766eb67207ab6c7a`; chisel-float dependency `3bfc89bc5dfa8a9d958266d7a772c5d84c264018`. Original arithmetic RTL is cloned unchanged into a separate private build checkout. Native matched-benchmark measurement boundaries, INT8 inputs, ternary weights, INT32 outputs, physical output tile32 and deterministic input fixtures remain fixed. This is native core evaluation, not a Rocket/DRAM timing campaign.

## Automated workflow

`sweep.py` clones pinned sources, checks provenance, elaborates wrapper-only overlays, builds Verilator executables, validates exhaustive key encodings, runs HDL smoke tests, verifies four repacked mu2 KV cases against the complete original cycle/traffic counters, runs new configurations, checks every INT32 output bit, generates tables/plots/reports, reviews compact files, commits and pushes this research branch only. Completed valid cases are content-hash checked and skipped. A process lock rejects duplicate concurrent launches. Failures are retained and block automatic publication.

Full validation uses exact int64 matrix multiplication, round-trip key decoding, full output files and immutable baseline input/weight/reference hashes. No tolerance adjustment. Recommendations rank all KU configurations, including the original two, by weighted cycles within matched nominal 16/32-term classes. All cycle-optimal ties are retained. Table-entry/feeder widths are structural descriptors, not measured PPA. No Vivado, production RTL modifications, merges or baseline overwrites.

## Files after completion

- `REPORT.md`: weighted results, objective recommendations and limitations.
- `results/projection_cycles.csv`: 50 verified case rows and all counters/hashes.
- `results/comparisons.csv`, `matched_parallelism.csv`: all six archived KU/LUMIXED peers, with separate effective R=1 versus nominal parallelism.
- `results/weighted_196_projection_cycles.csv`: 28Q+56KV+28O+56GateUp+28Down.
- `results/bottleneck_summary.csv`: reset, retirement, nonretiring core, readout and interface traffic.
- `results/adapter_validation.*`, `key_encoding_validation.json`: infrastructure validation.
- `results/upstream_support.json`, `failures.json`, `validation.json`: explicit support and all failures.
- `manifests/`, `source_manifest.json`: configurations, RTL/source/tool/script hashes.
- `figures/`: PNG, SVG and PDF comparisons.
- `raw_evidence_index.json`: SHA256 and size index for private fixtures, logs and RTL.
- `PUBLICATION_REVIEW.json`: final publication gate.

## Reproduction on this prepared machine

Run in PowerShell:

```powershell
wsl -d Ubuntu-E -- python3 /mnt/e/Storage/ChipyardSetup/LUMIXED-ku-config-sweep/research/KU_LEUVEN_CONFIGURATION_SWEEP/launch.py
```

This launches `nohup bash resume.sh` with a new session, standard input disconnected, and all output redirected to `/home/kioannou/ku-configuration-sweep-build/sweep.log`. It does not wait or monitor. Run the same command to resume. Direct foreground reproduction is `bash resume.sh` from WSL. Installed dependencies are reused; no environment installation or Vivado is performed.

Status:

```powershell
wsl -d Ubuntu-E -- cat /home/kioannou/ku-configuration-sweep-build/status.json
```

The local build directory retains generated RTL, simulator executables, encoded keys, activations, uncompressed ternary weights, expected/actual full outputs, command JSONs, raw logs, failures, PID and final verified `publication.json`. Large artifacts and caches are outside Git. Existing matched benchmark and R=1 evidence remain unchanged.

For another machine, recreate the pinned checkouts and toolchain described in the parent benchmark REPRODUCE.md, adjust the explicitly declared local root paths in sweep.py/resume.sh/launch.py, and provide authenticated Git for the authorized research push. Tested upstream uses Scala 2.13.14, Chisel 6.4.0, firtool 1.62.0, Verilator 5.022 and NumPy 2.2.6. Plotting uses the existing Matplotlib 3.10.9 installation. Parent production and matched baseline files are already included in this branch.
