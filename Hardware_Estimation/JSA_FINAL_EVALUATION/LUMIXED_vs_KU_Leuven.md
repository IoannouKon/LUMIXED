# LUMIXED versus KU Leuven

| ID | Configuration | LUT core/wrapper | FF core/wrapper | DSP core/wrapper | BRAM18 core/wrapper | BRAM36 core/wrapper | URAM core/wrapper |
|---|---|---|---|---|---|---|---|
| B1 | lumixed_compact_int | 29318/29318 | 4508/4927 | 0/0 | 16/16 | 8/8 | 0/0 |
| B2 | ku_int_16_terms | 1610/1610 | 1139/1274 | 0/0 | 0/0 | 0/0 | 0/0 |
| B3 | lumixed_wide_int | 52368/52368 | 6446/6865 | 0/0 | 32/32 | 16/16 | 0/0 |
| B4 | ku_int_32_terms | 2138/2138 | 1204/1401 | 0/0 | 0/0 | 0/0 | 0/0 |
| B5 | lumixed_compact_fp32 | 59291/59291 | 6950/7369 | 0/0 | 0/0 | 48/48 | 20/20 |
| B6 | ku_fp32_16_terms | 32831/32831 | 1050/1325 | 0/0 | 0/0 | 0/0 | 0/0 |

| ID | WNS / TNS ns | WHS / THS ns | STA at 50 MHz | Fmax estimate MHz | Static / dynamic / total W |
|---|---|---|---|---|---|
| B1 | 5.900 / 0.000 | 0.011 / 0.000 | PASS | 70.922 | 2.947 / 0.140 / 3.087 |
| B2 | 15.137 / 0.000 | 0.008 / 0.000 | PASS | 205.634 | 2.944 / 0.016 / 2.960 |
| B3 | 4.748 / 0.000 | 0.012 / 0.000 | PASS | 65.565 | 2.947 / 0.127 / 3.074 |
| B4 | 13.901 / 0.000 | 0.014 / 0.000 | PASS | 163.961 | 2.945 / 0.024 / 2.969 |
| B5 | 5.602 / 0.000 | 0.009 / 0.000 | PASS | 69.454 | 2.954 / 0.412 / 3.365 |
| B6 | -10.906 / -10488.104 | 0.024 / 0.000 | SETUP FAIL | 32.356 | 2.949 / 0.286 / 3.236 |

B1/B2 compare 16 nominal scalar terms per native issue (LUMIXED B8/RF8/YS2 versus KU mu2/L2/J4); B3/B4 compare 32 terms (B8/RF4/YS4 versus mu2/L4/J4). Runtime row counts below YS reduce active LUMIXED lanes. B5 uses exact FP32 partial accumulation; B6 uses KU native FP32 with zero optional FP adder pipeline stages. Scaling is off throughout. These are implementation points, not equal memory-resource or identical-rounding machines.

KU has 32 physical output columns, fixed elaborated K=3072 and deterministic activation/key feeds without backpressure; logical larger N is replayed in slabs. LUMIXED reserves maximum-R/K/N table/output storage and contains RoCC/TileLink DMA. The native input envelopes differ: KU L2 integer presents 8 bytes/cycle, L4 integer 16 bytes/cycle, FP32 L2 20 bytes/cycle; LUMIXED uses a 64-bit request/response path. B/C registered wrappers contain no common feeder SRAM. Source operand encodings differ even for the common ternary logical task.

B6 fails setup (-10.906 ns), while hold passes. Its long input-register-to-datapath path has 116 logic levels and 30.698 ns data delay, with 18.669 ns routing. Its 32.356-MHz setup estimate is not verified by a second implementation. All B6 reports remain included. See FINAL_SUMMARY.md for the full diagnosis.

Matched-benchmark cycle rows are preserved in `joined/`; K=1024/2048 KU rows are marked incompatible with these K=3072 hardware elaborations. Resident-data service models, initialization, table building and collection differ; native peak terms do not establish end-to-end throughput. Power is vectorless; area savings alone do not establish energy savings.
