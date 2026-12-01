# LUMIXED ID16 publication evaluation

Start with REPORT.md and PUBLICATION_TABLES.md. All 60 Rocket simulations and independent ordered-arithmetic checks are complete. Production RTL and previous evidence are unchanged.

- id16_projection_cycles.csv: every counter, pure weight-buffer wait and DMA profile.
- id8_vs_id16_projection_cycles.csv: matched stage deltas, speedups and reductions.
- weighted_196_projection_cycles.csv: 12 five-shape/196-call comparisons.
- numerical_accuracy.csv / retirement_order_comparison.json: errors and changed-order checks.
- configurations/, configuration_manifest.json, source_provenance.json, dependency_comparison.json: frozen provenance.
- baselines/: reused ID8 data.
- figures/: publication PDF/SVG/PNG.
- ppa/: subsequent Vivado inputs and RTL hashes; no Vivado execution.
- firmware_reference_manifest.json: unchanged ELF/reference members in the ID8 local archive.
- REPRODUCTION_COMMANDS.json and raw index/checksums: actual commands and local evidence.

## Reproduction

Restore the recorded Chipyard/toolchain workspace and original numerical/ID8 evidence. Export CHIPYARD_ROOT, ACCURACY_ROOT and ID8_ROOT. Use the recorded conda Python and frozen dependency hashes. The compact checkout excludes compiled simulators, toolchains and raw archives; obtaining those separately or rebuilding exact dependencies is required.

~~~bash
python prepare_configuration.py
python launch.py
python inspect_builds.py
python compare_runtime_objects.py
python compare_retirements.py
python prepare_vivado.py
python finalize_id16.py --archive /path/outside/repository/id16-publication-raw-evidence.tar.gz
~~~

Workers own disjoint geometries. Completed cases are reused on restart; preserve any failed attempt before retrying. Finalization rejects missing cases, altered inputs/firmware, arithmetic mismatches or unexplained fragment differences. Use a fresh run directory; never overwrite archives.

DMA capacity is the sole hardware constructor change. The API has no runtime DMA-ID cap, so ID8 firmware is reused verbatim. Read-only observers do not drive DUT signals. REPORT.md defines counter/occupancy boundaries and missing ID8 pure-wait evidence.
