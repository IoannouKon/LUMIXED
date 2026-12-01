# Figure captions

1. **Bitwise differences from exact accumulation.** Fraction of FP32 GEMM outputs differing bitwise between rounded and exact accumulation, by hardware geometry (rows), GEMM shape (columns), precision and scaling mode (panels). Annotations are percentages; color uses one common scale across panels. Inputs are the archived synthetic Qwen-shaped workload, not native end-to-end inference. See coverage.json for completeness.

2. **ULP error survival distributions.** Empirical fraction of finite output/reference pairs exceeding each ULP distance, for archived synthetic operands and native captured operands separately. Colors indicate weight precision; solid/dashed lines indicate scaling ON/OFF. Signed zeros have zero numerical ULP distance even when their bit patterns differ. All-zero distributions are identified in the legend. Nonfinite outputs are excluded from this finite-pair figure and reported explicitly in the tables.

3. **Stress errors and nonfinite outputs.** Maximum finite absolute error for six input families, with scaling OFF or group size 32/64/128. B8/RF4/YS4, ID8, R4/K384/N8; weight precisions are shown separately. Nonfinite outcomes with finite exact references are annotated rather than plotted as zero error. Axes use a symmetric-log scale to retain zero/subnormal and large errors in the same panel. These adversarial cases do not estimate typical workload frequencies.

Figures are exported as embedded-font PDF, SVG and 600-dpi PNG. Measurements are correlated across shared operand sets; no independent-sample confidence interval is implied.
