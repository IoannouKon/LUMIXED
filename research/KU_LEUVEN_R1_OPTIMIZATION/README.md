# R=1 parallelism redistribution experiment

Branch: research/ku-leuven-r1-optimization; parent matched benchmark commit 2b59d00abfb51576396cd8d90342f7f7d4d521ea.

30 new native-interface Verilator cases: B16/RF8/YS1 INT8 and FP32, B32/RF4/YS1 INT8; R=1/4; Q, KV, O, GateUp, Down. ID8, ternary W2, scaling OFF and rounded accumulation OFF. Reuses unchanged matched-benchmark tools, inputs and memory service latency 1. No Rocket system simulation or Vivado.

`bash resume.sh` runs compilation, simulations, strict full-output validation, baseline comparisons and final CSV/report/plot generation. Completed valid cases are hash-checked and skipped; a file lock rejects concurrent duplicate sweeps. New artifacts are local at `/home/kioannou/ku-leuven-r1-build`. No baseline files are overwritten. Exact integer/dyadic references, binary outputs, fixtures, logs and generated RTL remain there. `results/`, `manifests/`, `figures/`, `REPORT.md`, `source_manifest.json` and `raw_evidence_index.json` contain compact evidence after completion. Input hashes must match frozen baseline CSVs. Unfavorable results are retained.

Launch (WSL Bash):

```bash
mkdir -p /home/kioannou/ku-leuven-r1-build
nohup setsid bash /mnt/e/Storage/ChipyardSetup/LUMIXED-ku-r1/research/KU_LEUVEN_R1_OPTIMIZATION/resume.sh </dev/null >>/home/kioannou/ku-leuven-r1-build/sweep.log 2>&1 &
echo $!
```

Status: `cat /home/kioannou/ku-leuven-r1-build/status.json`.

The five shapes are weighted 28/56/28/56/28 = 196 projections. Stage counters overlap; nonselection-window cycles are not exclusively DMA stalls. This experiment evaluates resident cycle counts, not hardware PPA or general model accuracy. Publication and push require review in a subsequent session.
