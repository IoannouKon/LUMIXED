# Precision-specialized FP32 Gemmini baseline

This isolated, resumable experiment specializes the existing Edited Gemmini for signed W4/W2. W8 reuse is conditional on normalized generated core-closure identity, pinned numerical evidence and identical logical operands. Production LUMIXED and the original dirty Chipyard checkout are preserved.

## Run, inspect or resume

```bash
ROOT=/var/tmp/lumixed-gemmini-mixed-20261202
E="$ROOT/lumixed/verification/GEMMINI_MIXED_PRECISION_EVALUATION"
/home/kioannou/chipyard_1.13.0/.conda-env/bin/python -B "$E/prepare.py" --check
bash "$E/run_all.sh" start
bash "$E/run_all.sh" status
bash "$E/run_all.sh" resume
bash "$E/run_all.sh" finalize
```

The main log is `$ROOT/logs/workflow.log`, PID file `$ROOT/workflow.pid`, persistent status `status.json`. Successful, source-hash-matching simulation cases are skipped. Failed results/logs and prior attempts remain local. Two CPU/compiler workers within a two-CPU affinity, reduced priority, one Vivado job at a time with two threads; own competing Vivado jobs are queued, never interrupted. Firmware/simulation and implementation timeouts preserve failures, never label them PASS.

Sequence: provenance → unchanged-W8 closure and input checks → scalar/packing/scratchpad and Rocket smoke gates → 40 primary low-bit GEMMs → immutable tested core RTL handoff → licensing/device probe → eight sequential U250 implementations → reports/plots → validation → compact Git commit/push to `research/gemmini-mixed-precision-evaluation` → fresh-clone verification. No main merge. A failed numerical configuration cannot feed Vivado. A global setup/dependency failure halts with `fatal_failure.json`; inspect the precise log, fix in isolation, then resume.

Expected final tables incorporate 20 historical W8 GEMMs and four W8 implementations only if compatibility gates pass. Until final validation, all completion claims are provisional. `RESULTS.md` and `validation.json` describe actual outcomes; missing measurements remain absent. Routed timing failure and route failure are distinguished. Power is vectorless; setup-derived Fmax is an estimate, not a measured operating frequency.

## Sources and reproduction

`source/gemmini.patch` is relative to upstream `8c3f9923a44a2fe2c7930587be297d6d4f8c09ca`. Its four full Scala files override matching paths; `FPIntMac.scala` also supplies the prior custom file absent from the upstream tree. Apply only in an independent Gemmini clone. The patch also retains prior Edited Gemmini changes. `MixedPrecisionConfigs.scala` contains the exact hardware selectors. `PublicationGemminiConfigs.scala`, dependency manifests and upstream pins document the verified W8 family. The frozen LUMIXED source remains revision `13c701bce0dc2e45fd0dba9877b65ab35b2beae8`.

Cached generator/Scala JAR hashes are verified before reuse. Reproduction on this host uses the recorded installed compiler, Verilator, firtool and Vivado 2023.2 and the isolated `chipyard/` clone. All new writable caches, build products, firmware and checkpoints are beneath `$ROOT`, on `/var/tmp`, not `/home`. Original caches supply read-only inputs.

The canonical synthetic FP32/weight fixtures are retained in `$ROOT/cache/fixtures/`; corresponding original LUMIXED column-packed weights and canonical row-major logical INT8 hashes establish equal operands. They are not actual Qwen captures. The archive's exact original inputs are used rather than regenerated. Large raw logs/payloads, ELFs, simulators and DCPs stay local in `$ROOT/raw` and `$ROOT/cache`; `raw_manifest.json`, input manifests and `rtl_handoff_manifest.json` permit independent integrity checks. Source files, references, commands and compact original textual Vivado reports are published. To move this experiment to another machine, transfer the checksummed local raw fixtures and verified dependency JARs as well as this compact repository; there is no promise that changing tool versions preserves cycles or PPA.

The companion weight SRAM increases physical memory by 4KiB (W4) or 2KiB (W2), plus row tags. Logical row allocation remains SP32KiB; ACC4KiB is unchanged. No hidden increase in effective resident tile budget is used. See PACKING_ANALYSIS.md and LIMITATIONS.md for this deliberate compatibility tradeoff.
