# Gemmini precision-specialized evaluation

Actual primary results: 60/60 PASS; new 40/40. Hardware accounted: 12/12. Status: COMPLETE.

FP32 activation/accumulator/output, signed two's-complement W8/W4/W2. PE multiplication rounds RNE to FP32 before an RNE FP32 add. Qwen-shaped primary operands are the exact published synthetic LUMIXED bytes; weights are transposed and packed row-wise only, with each row byte-aligned. Group scaling, bias and nonlinearities are absent. The intended tiled reference uses exact integer dyadic PE products/sums and RNE accumulator addition at ascending K-tile boundaries. Unit tests independently exercise all weight values and FP32 specials with a two-round arbitrary-precision reference. NaN payloads are compared by class in scalar unit tests; matrix benchmarks use finite operands and bitwise outputs. No inference-quality claim.
Controller-active is the union of seven exclusive busy states; invocation includes CPU setup/loop/fence. Neither equals LUMIXED's FSM window exactly. Gemmini has independent read/write DMA pools and up-to-64-byte transactions, LUMIXED a shared pool and its native request sizes. mm_magic is unchanged. W8 firmware is reused; W4/W2 use a freestanding HTIF runtime and identical compiled firmware across IDs, with a different layout/runtime from historical W8. Source dependency JAR/host compiler qualifications from the W8 publication remain. Traffic.sv is a passive simulation-only bind observer, excluded from synthesis. Outstanding-weight/no-response cycles are a memory diagnostic, NOT isolated critical-path stalls. Array utilization is a logical-MAC/nominal-PE-cycle estimate, not observed switching. Missing old W8 traffic counters remain unavailable.


W8 is preserved behind compile-time branches, with normalized emitted closure checks before historical reuse. W4 uses a genuine 24x4 integer significand product. W2 uses sign, zero and a one-bit significand shift for -2; it is not ternary-only. IEEE zero/NaN/Inf handling remains before FP32 addition, including Inf*0 invalid. Low-bit PE stationary registers are W_BITS wide. No general FP32 multiplier or new LUT accelerator is introduced.
The existing shared FP32 scratchpad interface has 32-bit lane wires and a fixed loop-controller row namespace. Low-bit weights pass through these existing wires, then are stored in a genuinely W_BITS-wide companion SRAM and sign-extended on read. No 32-bit weight storage slot is used in that companion SRAM. A one-bit-per-row tag selects the FP32 or packed store at the same synchronous latency. Masking, queue backpressure and write arbitration are retained.
Logical SP residency and firmware budgeting remain the original 32KiB slot namespace; no new resident-tile advantage is exploited. Physical storage is explicitly larger: 32KiB FP32 SRAM + 4KiB W4 or 2KiB W2 packed SRAM + 2048/1024 row-tag bits for 4x4/8x8, plus the unchanged ACC4KiB. This is an honest interface-compatible implementation, not a fully capacity-reclaimed unified packed SRAM. A deeper address/allocator redesign could improve residency and is outside this version. All extra resources are included in PPA.


Narrow precision does not increase scalar products per PE per cycle. DMA, normalization, FP32 accumulation and control can dominate. Do not promise resource/cycle savings before actual reports. W8 resources are not summed across specialized alternatives. LUMIXED runtime W2/W4/W8 is one implementation; Gemmini uses separate compile-time points.
C1-C4 wrapper/clock/flow is reused, with path relocation and retention/black-box/report assertions only. New PPA must consume byte-identical tested core RTL. 50MHz/20ns U250/Vivado2023.2, one implementation/two threads, default vectorless power. Setup-derived Fmax is an estimate, not a frequency sweep or board measurement. Timing failure is distinct from routing failure. LUMIXED context and Gemmini native-port boundary differences prevent unqualified energy claims. Workload power, inference latency/quality and global optimality are not established. All missing counters/reports remain blank.


| Configuration | Active cycles (196 projections) | Invocation cycles | Accepted weight DMA request bytes |
|---|---:|---:|---:|
| G44_W2_ID16 | 156,549,092 | 156,604,168 | 110100480 |
| G44_W2_ID8 | 156,548,616 | 156,602,292 | 110100480 |
| G44_W4_ID16 | 156,578,632 | 156,635,640 | 220200960 |
| G44_W4_ID8 | 156,590,812 | 156,645,384 | 220200960 |
| G44_W8_ID16 | 163,442,832 | 163,494,548 | 440401920 |
| G44_W8_ID8 | 163,450,504 | 163,496,984 |  |
| G88_W2_ID16 | 81,360,328 | 81,415,376 | 110100480 |
| G88_W2_ID8 | 81,618,712 | 81,673,284 | 110100480 |
| G88_W4_ID16 | 79,549,904 | 79,603,636 | 220200960 |
| G88_W4_ID8 | 82,719,000 | 82,772,256 | 220200960 |
| G88_W8_ID16 | 80,097,024 | 80,147,088 |  |
| G88_W8_ID8 | 85,727,488 | 85,776,236 |  |

## Hardware measurements

| Configuration | Core LUT | Core FF | DSP | BRAM36 / 18 | URAM | Dynamic W | Setup estimate MHz | Timing pass |
|---|---:|---:|---:|---|---:|---:|---:|---|
| G44_W2_ID8 | 52610.0 | 24238.0 | 154.0 | 0.0/64.0 | 0.0 | 0.215 | 60.63913649869626 | True |
| G88_W2_ID8 | 120852.0 | 36754.0 | 161.0 | 0.0/0.0 | 0.0 | 0.227 | 59.62673662870431 | True |
| G44_W4_ID16 | 58158.0 | 25044.0 | 154.0 | 0.0/64.0 | 0.0 | 0.233 | 54.623914349702304 | True |
| G44_W4_ID8 | 56250.0 | 24382.0 | 154.0 | 0.0/64.0 | 0.0 | 0.22 | 56.16715344866323 | True |
| G44_W2_ID16 | 54329.0 | 24882.0 | 154.0 | 0.0/64.0 | 0.0 | 0.262 | 60.50704907121679 | True |
| G88_W2_ID16 | 120454.0 | 37364.0 | 161.0 | 0.0/0.0 | 0.0 | 0.297 | 57.573838447809315 | True |
| G88_W4_ID8 | 133210.0 | 37482.0 | 160.0 | 0.0/0.0 | 0.0 | 0.244 | 52.35602094240837 | True |
| G88_W4_ID16 | 132672.0 | 38017.0 | 160.0 | 0.0/0.0 | 0.0 | 0.252 | 53.536056534075705 | True |
| G44_W8_ID8 | 55064 | 26574 | 169 | 0/64 | 0 | 0.22 | 53.35040546308152 | true |
| G88_W8_ID8 | 129822 | 46156 | 224 | 0/0 | 0 | 0.305 | 50.484652665589664 | true |
| G44_W8_ID16 | 55554 | 27195 | 169 | 0/64 | 0 | 0.218 | 52.05893070956323 | true |
| G88_W8_ID16 | 129559 | 46752 | 224 | 0/0 | 0 | 0.297 | 50.27652086475616 | true |

Equivalent-precision cycle comparisons: LUMIXED has fewer controller-active cycles in 17/36 matched pairs. All geometries and unfavorable outcomes are retained in gemmini_vs_lumixed.csv. No cross-precision ratio is used as the primary comparison.

Reproduce/resume: `bash run_all.sh start`; report only: `python report.py`. Large raw artifacts are local; checksums are in raw_manifest.json. Sources/patch and configuration recipes are included. Historical W8 evidence commits: 92490c3 and 41f9ca3. No main branch merge or production LUMIXED edit.
