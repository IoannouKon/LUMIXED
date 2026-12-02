# LUMIXED group-scaling lane evaluation

Read REPORT.md and PUBLICATION_TABLES.md. All 30 new cases are validated against the 15 reused GROUP_SCALE_YS=4 Rocket results.

- all_lane_projection_cycles.csv: 45 baseline/variant projection records.
- cycle_comparison.csv: 30 per-projection stage deltas and overheads.
- weighted_196_projection_cycles.csv: nine precision/lane comparisons.
- new_projection_cycles.csv / bottleneck_summary.csv: measured variant counters and exclusive stall categories.
- numerical_accuracy.csv / retirement_comparison.json: exact-reference/4-lane errors and all operand/order checks.
- structural_RTL_comparison.json: actual arithmetic instance counts and archived RTL hashes.
- configurations/, configuration_manifest.json, source_provenance.json, memory_provenance.json: frozen provenance.
- figures/: publication PDF/SVG/PNG.
- REPRODUCTION_COMMANDS.json / firmware_reference_manifest.json / raw checksums/index: reproduction and separate local evidence.

## Detached, resumable reproduction

Restore the original Chipyard/toolchain and numerical/ID8 evidence. Export CHIPYARD_ROOT, ACCURACY_ROOT and ID8_ROOT. Use the recorded conda Python and frozen generator hashes. Compiled simulators, tools and raw archives are intentionally outside Git.

~~~bash
python sweep.py --detach
~~~

The detached coordinator redirects output to cache/sweep.log and per-lane worker logs. A process lock prevents duplicate runs. It skips completed valid cases, preserves incomplete/invalid attempts, and automatically performs structural inspection, arithmetic/order analysis, reporting, raw archiving and publication review. cache/completion.json signals READY or FAILED. No progress polling is needed. Rerun the same command to resume; successful simulations are not repeated. The coordinator never pushes or merges automatically.

The original firmware is referenced by hash/member in the preserved ID8 raw archive. The new archive contains logs, outputs, retirement records, profiles, RTL and build evidence, excluding simulator binaries/caches. Exact reproduction requires those external data/dependency archives or their recorded source rebuilds.

The only hardware constructor change is GROUP_SCALE_YS. Passive simulation observers do not drive DUT signals. Cycle total is load_x + generate_brams + load_w_and_select + store_o; load-W and selection overlap. load_x includes scale preload. Positive overhead is slower. There are no measured hardware savings in this study.
