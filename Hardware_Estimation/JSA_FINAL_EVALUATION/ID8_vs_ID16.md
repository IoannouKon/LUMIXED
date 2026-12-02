# ID8 versus ID16

The eight ID8 configurations are contextual **previous measurements**, not reruns. They cover B4/RF4/YS4, B8/RF4/YS4, B8/RF8/YS2 and B16/RF4/YS2 with scaling OFF/ON. Only B8/RF4/YS4 and B8/RF8/YS2 have new matched-geometry ID16 points. The other four historical points have no ID16 counterpart in this batch.

| ID8 | ID16 | Geometry/scaling | Recorded Scala source match | Controlled ID-only attribution |
|---|---|---|---|---|
| H2 | A1 | B8_RF4_YS4_ID16_unscaled | 7/13 | No |
| H6 | A2 | B8_RF4_YS4_ID16_scaled | 13/13 | No |
| H3 | A3 | B8_RF8_YS2_ID16_unscaled | 7/13 | No |
| H7 | A4 | B8_RF8_YS2_ID16_scaled | 13/13 | No |

| ID | Configuration | LUT core/wrapper | FF core/wrapper | DSP core/wrapper | BRAM18 core/wrapper | BRAM36 core/wrapper | URAM core/wrapper |
|---|---|---|---|---|---|---|---|
| H2 | B8_RF4_YS4_ID8_OFF_ROUNDED_PIPELINED | 122823/123277 | 10401/12266 | 0/0 | 0/1 | 96/110 | 0/0 |
| A1 | B8_RF4_YS4_ID16_unscaled | 126829/127284 | 11055/12930 | 0/0 | 0/1 | 96/110 | 0/0 |
| H6 | B8_RF4_YS4_ID8_ON_ROUNDED_FMA | 157986/158429 | 21434/23289 | 10/10 | 0/1 | 225/239 | 0/0 |
| A2 | B8_RF4_YS4_ID16_scaled | 161065/161510 | 22038/23903 | 10/10 | 0/1 | 225/239 | 0/0 |
| H3 | B8_RF8_YS2_ID8_OFF_ROUNDED_PIPELINED | 60504/60955 | 6488/8351 | 0/0 | 0/1 | 56/70 | 0/0 |
| A3 | B8_RF8_YS2_ID16_unscaled | 59988/60441 | 7005/8878 | 0/0 | 0/1 | 56/70 | 0/0 |
| H7 | B8_RF8_YS2_ID8_ON_ROUNDED_FMA | 78354/78794 | 12245/14099 | 6/6 | 0/1 | 185/199 | 0/0 |
| A4 | B8_RF8_YS2_ID16_scaled | 78811/79253 | 12778/14642 | 6/6 | 0/1 | 185/199 | 0/0 |

| ID | WNS / TNS ns | WHS / THS ns | STA at 50 MHz | Fmax estimate MHz | Static / dynamic / total W |
|---|---|---|---|---|---|
| H2 | 0.424 / 0.000 | 0.003 / 0.000 | PASS | 51.083 | 2.953 / 0.402 / 3.354 |
| A1 | 0.756 / 0.000 | 0.007 / 0.000 | PASS | 51.964 | 2.951 / 0.313 / 3.264 |
| H6 | 3.740 / 0.000 | 0.014 / 0.000 | PASS | 61.501 | 2.955 / 0.487 / 3.443 |
| A2 | 4.362 / 0.000 | 0.014 / 0.000 | PASS | 63.947 | 2.955 / 0.494 / 3.449 |
| H3 | 0.851 / 0.000 | 0.010 / 0.000 | PASS | 52.222 | 2.948 / 0.182 / 3.131 |
| A3 | 0.787 / 0.000 | 0.014 / 0.000 | PASS | 52.048 | 2.949 / 0.203 / 3.152 |
| H7 | 3.741 / 0.000 | 0.004 / 0.000 | PASS | 61.504 | 2.952 / 0.333 / 3.285 |
| A4 | 5.005 / 0.000 | 0.009 / 0.000 | PASS | 66.689 | 2.952 / 0.326 / 3.278 |

All points share Vivado 2023.2, U250 xcu250-figd2104-2-e, a 20-ns clock and the registered autonomous-context family. ID16 changes source IDs from 3 to 4 bits and in-flight tracking from 8 to 16 while preserving the service queue depth and 64KiB SRAM. This makes nominal interface/resource boundaries comparable, but does not establish a single controlled hardware-parameter experiment across different provenance snapshots.

**OFF:** Six of 13 archived production source hashes differ from the frozen source used for new ID16. Functional equivalence of those differing source files is not independently established. **ON:** All 13 Scala hashes match, but compiled generator/dependency identities differ. Historical placement used eight threads; new placement used two, which can affect physical results. Full historical generated RTL closures are unavailable. Therefore LUT/FF/timing/power deltas may be described, but cannot be attributed solely to the DMA-ID change. `id8_id16_pairs.csv/json` records this explicitly.

Historical core counts come from original hierarchy reports; wrapper totals and exact top-level DSP primitive counts are crosschecked against original utilization reports and the published historical CSV. Legacy core-only primitive lists, full parameter product dumps and runtimes are null where not preserved. Every available original legacy report remains byte-preserved under `historical/H*/` in reports.tar.gz.

Cycle joins use nominal geometry/format/scale matches and retain source/binary and simulation-service qualifications. Measured system throughput, maximum operating frequency and workload energy remain null. No legacy number is substituted for a new ID16 measurement.
