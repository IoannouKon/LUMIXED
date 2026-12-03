# Historical Qwen verification

This directory retains the saved validation summaries and
[`summarize.py`](summarize.py), which reads an existing run directory.
The executable capture runner and its harness were excluded from v1.0.1.
They require the historical `Linear-sw.c` layout and external captures.

For reproducibility, see the [original runner and instructions at v1.0.0](https://github.com/IoannouKon/LUMIXED/tree/7b4c868c6567bc67ab4b83c76dde5b180e172bfb/software/QWEN_VERIFY).
Use the [current software tests](../tests/README.md) for a bare-metal GEMM
and the [release validation](../../verification/V1_RELEASE_VALIDATION/README.md)
for recorded V1 results.
