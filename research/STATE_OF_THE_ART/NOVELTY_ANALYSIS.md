# Novelty and claim boundaries

| Candidate | Classification | Evidence and implication |
|---|---|---|
| LUT multiplication, online activation-derived tables and reuse across columns | Already demonstrated | FIGLUT §§III-A–E, LUT Tensor Core §3 and KU Leuven §§II–III amortize activation-derived entries. MxGLUT Algorithm 1 specifically enumerates scalar FP mantissa products. |
| Runtime W8/W4/W2 | Incremental extension at capability level | FIGLUT already supports multiple precisions in fixed hardware and evaluates Q8/Q4 variants. LUT Tensor Core supports weight-plane precision flexibility. FIGFLEX is a bit-parallel variable-precision precedent. LUMIXED's exact combination of signed scalar lookup and runtime depth reuse is the narrower candidate. |
| Even-multiple recurrence with odd correction, precision-dependent window capacity | Potentially original architecture | In the reviewed paper set, the combination of full signed scalar weight decode, fixed SRAM footprint and precision-dependent activation residency is the strongest distinction. A priority claim would need a broader historical search, including distributed arithmetic and related patent documents. Demonstrate impact with a window/counter analysis and matched ternary baseline. |
| Configurable B/RF/YS | Incremental and potentially original mapping | Banking, tiling and generator DSE are precedented. Explain B × YS bank organization and how RF and W change window capacity. Show Pareto trade-offs and isolate relevant factors. |
| Lower-precision effective throughput | Implementation result | Verified in the exact archived workloads. FIGLUT and LUT Tensor Core show weight-plane scaling, and FIGFLEX offers bit-parallel precision scaling. LUMIXED's lower W changes build cost, residency and traffic. A general W-dependent issue-width claim lacks support in the primary dense path. |
| Exact/rounded accumulation | Incremental arithmetic plus integration | Exact fixed-point accumulation and rounding are established floating-point techniques. Co-evaluation of one-final-round and window-rounded options in the same configurable coprocessor is valuable. A universal FP numerical-superiority claim is unsupported. |
| Deferred per-group scaling | Potentially original scheduling | The specific proposal is tag-and-retire bank fragments across scale boundaries with resource-shared updates. LUTIC is a precedent for deferred decode in group-wise FP–INT lookup. Group scaling and FP FMA are established. Demonstrate boundary crossing, fragment ordering and an aligned/deferred or meaningful counter-based comparison. |
| FP16 scale and FP32 FMA | Implementation advantage | Exact widening and fused update reduce the number of roundings inside a retirement operation. Area/power impact depends on wrapper, lane allocation and fragment traffic. |
| DSP-free unscaled and 6–10 DSP scaled | Demonstrated implementation advantage | Routed results verify the DSP footprint on U250 for the documented wrappers. DSP-free ternary designs already exist. FP32 capability with signed multibit runtime support makes the footprint useful. |
| RISC-V/RoCC and TileLink | Integration contribution | Prior RISC-V accelerators such as Gemmini establish the integration pattern. Show the ABI, command lifecycle, DMA traffic and reproducibility. |
| General performance, efficiency or model-quality superiority | Unsupported | Current evidence establishes internal cycle and hardware trade-offs. A direct LUT comparison and workload power are absent. |

## Four manuscript contributions

1. A banked FPGA scalar product-table organization for FP32 activation and runtime signed W8/W4/W2, derived from an even-multiple recurrence and a precision-dependent window capacity.
2. A bank-fragment retirement mechanism for group-wise FP16 scaling across activation windows, with exact and rounded numerical contracts and a shared FP32 FMA implementation in rounded mode.
3. An integrated RISC-V coprocessor artifact with DMA, weight/row reuse, output SRAM and per-stage instrumentation, allowing a reader to reproduce scheduling behavior.
4. A multi-geometry evaluation across verification, measured controller cycles and timing-qualified FPGA resource vectors, extended with an independently implemented ternary LUT point and a conventional W8 baseline. State separately which evidence supports each claim.

Lead with the implementation and its architectural trade-offs. The paper can retain the narrow contribution if a specialist is faster at matched ternary compute. [Literature review](LITERATURE_REVIEW.md) · [Architecture](LUMIXED_ARCHITECTURE.md) · [Benchmark protocol](MATCHED_BENCHMARK_PLAN.md)
