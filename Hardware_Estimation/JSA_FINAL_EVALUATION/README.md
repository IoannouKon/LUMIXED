# Final LUMIXED V1 Vivado publication evaluation

**14/14 implementations completed and routed; 13 pass setup and hold at the 20-ns internal constraint. B6 is preserved with setup failure and passing hold.** No new experiments or RTL changes were made for this publication. Eight previous validated ID8 points are included separately as contextual historical measurements, for 22 total hardware points.

Vivado 2023.2 build 4029153; part `xcu250-figd2104-2-e`; target 20 ns (50 MHz); default synthesis/optimization/placement/physical-optimization/routing directives with hierarchy retained. New runs used one implementation, two threads and low priority. Historical runs used eight threads. Every original report is byte-preserved in `reports.tar.gz`; `reports_manifest.json` supplies its member list, original sources and SHA256 hashes. Checkpoints, generated RTL, EDIF, binaries and temporary files remain local with checksum manifests in `provenance/*/local_binary_artifacts.json`.

## New utilization

Values are **accelerator core / complete wrapper**. LUTs include logic, LUTRAM and SRL; the separate logic/LUTRAM/SRL columns are in CSV/JSON. BRAM18/36 and URAM are physical primitive counts, not capacities.

| ID | Configuration | LUT core/wrapper | FF core/wrapper | DSP core/wrapper | BRAM18 core/wrapper | BRAM36 core/wrapper | URAM core/wrapper |
|---|---|---|---|---|---|---|---|
| A1 | B8_RF4_YS4_ID16_unscaled | 126829/127284 | 11055/12930 | 0/0 | 0/1 | 96/110 | 0/0 |
| A2 | B8_RF4_YS4_ID16_scaled | 161065/161510 | 22038/23903 | 10/10 | 0/1 | 225/239 | 0/0 |
| A3 | B8_RF8_YS2_ID16_unscaled | 59988/60441 | 7005/8878 | 0/0 | 0/1 | 56/70 | 0/0 |
| A4 | B8_RF8_YS2_ID16_scaled | 78811/79253 | 12778/14642 | 6/6 | 0/1 | 185/199 | 0/0 |
| B1 | lumixed_compact_int | 29318/29318 | 4508/4927 | 0/0 | 16/16 | 8/8 | 0/0 |
| B2 | ku_int_16_terms | 1610/1610 | 1139/1274 | 0/0 | 0/0 | 0/0 | 0/0 |
| B3 | lumixed_wide_int | 52368/52368 | 6446/6865 | 0/0 | 32/32 | 16/16 | 0/0 |
| B4 | ku_int_32_terms | 2138/2138 | 1204/1401 | 0/0 | 0/0 | 0/0 | 0/0 |
| B5 | lumixed_compact_fp32 | 59291/59291 | 6950/7369 | 0/0 | 0/0 | 48/48 | 20/20 |
| B6 | ku_fp32_16_terms | 32831/32831 | 1050/1325 | 0/0 | 0/0 | 0/0 | 0/0 |
| C1 | gemmini_4x4_id8 | 55064/55064 | 26574/27672 | 169/169 | 64/64 | 0/0 | 0/0 |
| C2 | gemmini_8x8_id8 | 129822/129822 | 46156/47254 | 224/224 | 0/0 | 0/0 | 0/0 |
| C3 | gemmini_4x4_id16 | 55554/55554 | 27195/28295 | 169/169 | 64/64 | 0/0 | 0/0 |
| C4 | gemmini_8x8_id16 | 129559/129559 | 46752/47852 | 224/224 | 0/0 | 0/0 | 0/0 |

## New timing and vectorless power

| ID | WNS / TNS ns | WHS / THS ns | STA at 50 MHz | Fmax estimate MHz | Static / dynamic / total W |
|---|---|---|---|---|---|
| A1 | 0.756 / 0.000 | 0.007 / 0.000 | PASS | 51.964 | 2.951 / 0.313 / 3.264 |
| A2 | 4.362 / 0.000 | 0.014 / 0.000 | PASS | 63.947 | 2.955 / 0.494 / 3.449 |
| A3 | 0.787 / 0.000 | 0.014 / 0.000 | PASS | 52.048 | 2.949 / 0.203 / 3.152 |
| A4 | 5.005 / 0.000 | 0.009 / 0.000 | PASS | 66.689 | 2.952 / 0.326 / 3.278 |
| B1 | 5.900 / 0.000 | 0.011 / 0.000 | PASS | 70.922 | 2.947 / 0.140 / 3.087 |
| B2 | 15.137 / 0.000 | 0.008 / 0.000 | PASS | 205.634 | 2.944 / 0.016 / 2.960 |
| B3 | 4.748 / 0.000 | 0.012 / 0.000 | PASS | 65.565 | 2.947 / 0.127 / 3.074 |
| B4 | 13.901 / 0.000 | 0.014 / 0.000 | PASS | 163.961 | 2.945 / 0.024 / 2.969 |
| B5 | 5.602 / 0.000 | 0.009 / 0.000 | PASS | 69.454 | 2.954 / 0.412 / 3.365 |
| B6 | -10.906 / -10488.104 | 0.024 / 0.000 | SETUP FAIL | 32.356 | 2.949 / 0.286 / 3.236 |
| C1 | 1.256 / 0.000 | 0.010 / 0.000 | PASS | 53.350 | 2.948 / 0.220 / 3.168 |
| C2 | 0.192 / 0.000 | 0.010 / 0.000 | PASS | 50.485 | 2.950 / 0.305 / 3.255 |
| C3 | 0.791 / 0.000 | 0.010 / 0.000 | PASS | 52.059 | 2.948 / 0.218 / 3.166 |
| C4 | 0.110 / 0.000 | 0.010 / 0.000 | PASS | 50.277 | 2.950 / 0.297 / 3.247 |

## Eight historical ID8 points (not rerun)

| ID | Configuration | LUT core/wrapper | FF core/wrapper | DSP core/wrapper | BRAM18 core/wrapper | BRAM36 core/wrapper | URAM core/wrapper |
|---|---|---|---|---|---|---|---|
| H1 | B4_RF4_YS4_ID8_OFF_ROUNDED_PIPELINED | 63295/63748 | 6414/8280 | 0/0 | 0/1 | 56/70 | 0/0 |
| H2 | B8_RF4_YS4_ID8_OFF_ROUNDED_PIPELINED | 122823/123277 | 10401/12266 | 0/0 | 0/1 | 96/110 | 0/0 |
| H3 | B8_RF8_YS2_ID8_OFF_ROUNDED_PIPELINED | 60504/60955 | 6488/8351 | 0/0 | 0/1 | 56/70 | 0/0 |
| H4 | B16_RF4_YS2_ID8_OFF_ROUNDED_PIPELINED | 127104/127556 | 10617/12480 | 0/0 | 0/1 | 104/118 | 0/0 |
| H5 | B4_RF4_YS4_ID8_ON_ROUNDED_FMA | 79705/80151 | 12677/14534 | 10/10 | 0/1 | 185/199 | 0/0 |
| H6 | B8_RF4_YS4_ID8_ON_ROUNDED_FMA | 157986/158429 | 21434/23289 | 10/10 | 0/1 | 225/239 | 0/0 |
| H7 | B8_RF8_YS2_ID8_ON_ROUNDED_FMA | 78354/78794 | 12245/14099 | 6/6 | 0/1 | 185/199 | 0/0 |
| H8 | B16_RF4_YS2_ID8_ON_ROUNDED_FMA | 159194/159635 | 21081/22935 | 6/6 | 0/1 | 233/247 | 0/0 |

| ID | WNS / TNS ns | WHS / THS ns | STA at 50 MHz | Fmax estimate MHz | Static / dynamic / total W |
|---|---|---|---|---|---|
| H1 | 1.357 / 0.000 | 0.010 / 0.000 | PASS | 53.639 | 2.949 / 0.228 / 3.177 |
| H2 | 0.424 / 0.000 | 0.003 / 0.000 | PASS | 51.083 | 2.953 / 0.402 / 3.354 |
| H3 | 0.851 / 0.000 | 0.010 / 0.000 | PASS | 52.222 | 2.948 / 0.182 / 3.131 |
| H4 | 0.038 / 0.000 | 0.010 / 0.000 | PASS | 50.095 | 2.952 / 0.383 / 3.335 |
| H5 | 4.313 / 0.000 | 0.010 / 0.000 | PASS | 63.747 | 2.952 / 0.344 / 3.296 |
| H6 | 3.740 / 0.000 | 0.014 / 0.000 | PASS | 61.501 | 2.955 / 0.487 / 3.443 |
| H7 | 3.741 / 0.000 | 0.004 / 0.000 | PASS | 61.504 | 2.952 / 0.333 / 3.285 |
| H8 | 4.452 / 0.000 | 0.012 / 0.000 | PASS | 64.317 | 2.954 / 0.444 / 3.398 |

## B6 setup failure

The design is fully routed, has zero unresolved black boxes and zero DRC violations. Its Tcl exit code 1 intentionally signals the final timing failure; this is not a missing or aborted implementation. WNS is -10.906 ns, TNS -10488.104 ns over 1024 failing setup endpoints. Hold passes with WHS 0.024 ns and THS 0.

The worst path is `core_io_activations_0_reg[58]/C` to `core/core/datapath/reg_16_reg[10]/D`. It has 116 logic levels, 30.698 ns data delay (12.028 ns logic and 18.669 ns routing), against a 20.000 ns requirement. This path includes the native-boundary input register into the KU FP datapath. The KU recipe uses zero optional FP adder pipeline registers. The combination of a deep combinational arithmetic path and routing delay explains the observed violation; no retiming, RTL repair, clock relaxation or rerun was performed. The core-only internal-register diagnostic has a different boundary and cannot replace the failing wrapper-inclusive result. Estimated Fmax 32.356 MHz is not a timing-verified operating point.

## Joined simulation evidence

`joined/verilator_hardware.csv` and `.json` retain **260** original cycle rows: 60 ID16, 120 historical ID8, 20 Gemmini, and 60 matched-benchmark rows. `joined/source_manifest.json` pins every included original dataset; `validation.json` and `joined/validation.json` record cross-checks. Geometry, arithmetic, input hashes, cycle boundaries and missing exact RTL identity are explicit. KU cycle rows for K=1024/2048 do not match these K=3072 hardware elaborations and are ineligible for direct resource/time joins. Only K=3072 rows have matching elaborated K. No measured throughput or energy is manufactured.

## Comparability and limitations

All frequency statements are scoped to these OOC constraints. A cases have the archived autonomous registered host and 64-KiB external service SRAM; B/C have registered native ports and no common external-memory feeder. Clock-only B/C constraints deliberately leave external I/O delays unspecified. `check_timing` reports zero no-clock and unconstrained **internal** endpoints, but many no-input/no-output-delay ports; OOC logs also contain HD.CLK_SRC/HD.PARTPIN_LOCS warnings. No board I/O, DDR, system clock or maximum operating frequency is verified.

Power is **vectorless estimated complete-wrapper/device power**, with no simulation activity file. It is not measured workload power or energy. A core-only power total was not preserved and is null. A setup-derived Fmax is an arithmetic estimate at one placement/route point; it is not demonstrated or reimplemented at that frequency. `sta_verified_internal_frequency_mhz=50` is provided only for setup AND hold passing cases; all board-measured and maximum-verified frequency fields are null.

The expected publication base JAR `7338b34b55d2e99cc5c53e60e2c3d02203ea5227a6556ce49c576851460888e8` was unavailable. PPA regeneration consumed archived JAR `03bb18256b54623db41fb1636de6d4ab73c5337bb4ccbd019ea5bbfc133cdb4a` and freshly compiled the unchanged frozen LUMIXED Scala. Do not claim byte-identical historical elaboration or controlled ID-only timing changes from nominal configuration equality. Exact simulator-to-PPA core RTL identity is established for Gemmini by copying its validated generated source closure, not for every LUMIXED/KU cycle pairing.

DRC errors are zero; warnings are retained rather than suppressed. They include DSP input/output pipeline recommendations and OOC no-routable-load warnings. Configured Gemmini SP32KiB/ACC4KiB capacity does not imply a particular physical BRAM count: the 8x8 cases report zero BRAMs and map storage into other resources. No architecture was altered to change that inference.

Complete evaluated GemminiArrayConfig product dumps and some legacy parameter/RTL identities were not preserved. Source expressions/default recipes and validated parameters are supplied; unresolved evaluated values are null. Optional Scala `None` scale arguments are known disabled settings, distinguished by `scaling=false` and retained source expressions.

See `LUMIXED_vs_KU_Leuven.md`, `LUMIXED_vs_Gemmini.md`, `ID8_vs_ID16.md`, `configuration_manifest.json`, and `validation.json`. Machine-readable nulls denote unavailable evidence, never assumed equivalence.
