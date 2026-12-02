# LUMIXED versus Gemmini

| ID | Configuration | LUT core/wrapper | FF core/wrapper | DSP core/wrapper | BRAM18 core/wrapper | BRAM36 core/wrapper | URAM core/wrapper |
|---|---|---|---|---|---|---|---|
| A1 | B8_RF4_YS4_ID16_unscaled | 126829/127284 | 11055/12930 | 0/0 | 0/1 | 96/110 | 0/0 |
| A2 | B8_RF4_YS4_ID16_scaled | 161065/161510 | 22038/23903 | 10/10 | 0/1 | 225/239 | 0/0 |
| A3 | B8_RF8_YS2_ID16_unscaled | 59988/60441 | 7005/8878 | 0/0 | 0/1 | 56/70 | 0/0 |
| A4 | B8_RF8_YS2_ID16_scaled | 78811/79253 | 12778/14642 | 6/6 | 0/1 | 185/199 | 0/0 |
| C1 | gemmini_4x4_id8 | 55064/55064 | 26574/27672 | 169/169 | 64/64 | 0/0 | 0/0 |
| C2 | gemmini_8x8_id8 | 129822/129822 | 46156/47254 | 224/224 | 0/0 | 0/0 | 0/0 |
| C3 | gemmini_4x4_id16 | 55554/55554 | 27195/28295 | 169/169 | 64/64 | 0/0 | 0/0 |
| C4 | gemmini_8x8_id16 | 129559/129559 | 46752/47852 | 224/224 | 0/0 | 0/0 | 0/0 |

| ID | WNS / TNS ns | WHS / THS ns | STA at 50 MHz | Fmax estimate MHz | Static / dynamic / total W |
|---|---|---|---|---|---|
| A1 | 0.756 / 0.000 | 0.007 / 0.000 | PASS | 51.964 | 2.951 / 0.313 / 3.264 |
| A2 | 4.362 / 0.000 | 0.014 / 0.000 | PASS | 63.947 | 2.955 / 0.494 / 3.449 |
| A3 | 0.787 / 0.000 | 0.014 / 0.000 | PASS | 52.048 | 2.949 / 0.203 / 3.152 |
| A4 | 5.005 / 0.000 | 0.009 / 0.000 | PASS | 66.689 | 2.952 / 0.326 / 3.278 |
| C1 | 1.256 / 0.000 | 0.010 / 0.000 | PASS | 53.350 | 2.948 / 0.220 / 3.168 |
| C2 | 0.192 / 0.000 | 0.010 / 0.000 | PASS | 50.485 | 2.950 / 0.305 / 3.255 |
| C3 | 0.791 / 0.000 | 0.010 / 0.000 | PASS | 52.059 | 2.948 / 0.218 / 3.166 |
| C4 | 0.110 / 0.000 | 0.010 / 0.000 | PASS | 50.277 | 2.950 / 0.297 / 3.247 |

Gemmini C1/C2 are 4x4/8x8 ID8; C3/C4 are 4x4/8x8 ID16. All use FP32 activations and accumulation/output, signed INT8 DRAM weights, WS, SP32KiB/ACC4KiB, DMA64 bits/max64 bytes, acc_read_small_width=false, has_dw_convs=false and no scales. Gemmini stores weights in FP32-sized SRAM slots in edited mode; the signed W8 input contract is not an INT8-sized scratchpad storage claim. Exact source recipes, all constructor source expressions and validated fields accompany the manifests. The copied simulated top hashes and completed 20/20 primary, 12/12 smoke evidence are pinned to validation commit `92490c3bb43d6e4f1b830740bd5a4f73ceff13c9`.

Only W8, scaling-OFF LUMIXED rows provide a nominal same-precision arithmetic task for Gemmini comparisons. Even those use different subtotal/FMA accumulation orders and round differently. W2/W4 rows are cross-precision comparisons, and scaling-ON computes another operation. No equal-numerical-workload assertion is made for those rows.

The LUMIXED A wrapper includes an autonomous host and 64KiB service SRAM; the Gemmini wrapper registers all native ports without a host/external service memory. Compare core and wrapper costs separately. Simulated cycles run under Rocket and mm_magic service, not an implemented shared external-memory subsystem. The joins pin exact Gemmini core RTL identity but retain this service/boundary qualification. Old unmatched Gemmini ID16 PPA is never transferred.

All four Gemmini points pass internal setup/hold at 50 MHz. Their DRC warnings (DSP pipeline guidance and OOC output no-load warnings) are archived. The 8x8 logical memory configuration is unchanged despite zero physical BRAM primitives; report LUTRAM and FF costs rather than treating BRAM count as capacity. Fmax and power are estimates; no board measurement or workload energy is claimed.
