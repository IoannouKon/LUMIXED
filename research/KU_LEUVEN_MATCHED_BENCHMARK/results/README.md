# Evidence files

The raw suite CSVs carry one row per attempted DUT/workload point. PASS requires every output to match the independent reference, with a separate count for signed-zero bit differences in FP32. Inputs, encoded weights, outputs, native wrappers and builds are identified by SHA256. The text files are sufficient to audit the reported comparisons and regenerate the larger local artifacts.

- `int-smoke.csv` and `fp32-smoke.csv` validate odd-K tails, partial tiles, zeros and signed extremes.
- `int-qwen.csv` and `fp32-qwen.csv` contain the primary resident-data cycles and phase/traffic counters.
- `int-latency6.csv` and `int-sensitivity.csv` separate fixed-response and sparsity sensitivities from the primary trials.
- `paired.csv` contains only case-by-case matches passing the reference checks on both DUTs, with all logical operand hashes verified.
- `weighted.csv` weights the five shapes by their 28-layer projection counts, provided every shape in the row is successful.
- `coverage.json` reports the number of comparable cases and any exclusions.
- `provenance.json` records source revisions, tool versions and emitted RTL correspondence.
- `wrapper_preflight.json` records the six lint-only source bundle results.

Rows use native-interface definitions in [BOUNDARY.md](../BOUNDARY.md). A blank counter is inapplicable to the other architecture. In the compact integer run, K=1024 KU Leuven entries were replayed after forcing Verilator to rebuild the feeder object. Compiler and simulator output and binary fixtures can be recreated locally using [REPRODUCE.md](../REPRODUCE.md).
