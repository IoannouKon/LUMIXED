# Frozen V1 performance-model validation

This is an architectural cycle estimator with global per-memory/source-cohort calibration, not a cycle-exact simulator. No new Verilator simulations or Vivado runs were executed. Accuracy objectives are aspirations; observed errors and unsupported folds below remain included.

Unified measurements: 732; development: 520; locked: 212. See dataset_audit.json for original 240 recovery, reused evidence deduplication and omitted numerical-only/KU tables. Only LUMIXED labels are used. Historical source/class provenance is explicitly separate from frozen V1.

## Validation protocol

The protocol and feature basis are fixed before executing calibration. Connected components of shared activation OR weight hashes span geometry, precision, arithmetic, profile and row-subset experiments. Locked components are chosen by hash before fitting. All locked targets remain excluded from published coefficients. Each CV fold additionally purges related input components; zero compatible training data is reported as unsupported, not silently dropped or borrowed from another memory/revision cohort. Combined shape/geometry tests use held-out intersections and exclude both dimensions from training. No workload names or measured-cycle lookups enter predictions.

A conventional marginal geometry/configuration/R/lane holdout can purge nearly all compatible labels because the original sweeps reuse the same input tensors. Coverage is therefore a primary result. Low MAPE on the remaining subset does not establish accuracy on unsupported cases. Reproduced v8.1 historical CV is supplemental and retains its original same-operand protocol; its scores are not interchangeable with strict new CV. Embedded old v8.1 coefficients saw all original 240 targets and are an in-sample baseline.

| Protocol | Cases | Predicted | Unsupported | MAPE % | Median % | P95 % | Maximum % | Signed bias % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| locked_holdout | 212 | 212 | 0 | 5.7281 | 4.1814 | 19.5005 | 28.4604 | -0.9211 |
| strict_activation_rows | 520 | 60 | 460 | 3.0183 | 0.1935 | 14.8936 | 14.8936 | 1.5281 |
| strict_combined_unseen_shape_geometry | 520 | 520 | 0 | 7.5753 | 2.5783 | 28.1742 | 62.0092 | 1.7224 |
| strict_configuration | 520 | 90 | 430 | 66.7828 | 54.8857 | 233.2912 | 253.9671 | 66.6132 |
| strict_dma_id | 520 | 0 | 520 | unavailable | unavailable | unavailable | unavailable | unavailable |
| strict_geometry | 520 | 66 | 454 | 65.0294 | 39.4023 | 234.4272 | 253.9671 | 64.7982 |
| strict_group_scale_lanes | 240 | 48 | 192 | 69.6312 | 73.4006 | 196.1837 | 234.5650 | 68.9961 |
| strict_shape | 520 | 520 | 0 | 5.3218 | 2.5380 | 19.9762 | 28.1613 | 0.4741 |
| training | 520 | 520 | 0 | 5.0272 | 1.6606 | 19.4206 | 23.9411 | 0.9277 |
| v81_locked_holdout | 48 | 48 | 0 | 6.7027 | 2.5749 | 20.7938 | 32.5541 | 4.8005 |
| v81_strict_activation_rows | 192 | 0 | 192 | unavailable | unavailable | unavailable | unavailable | unavailable |
| v81_strict_combined_unseen_shape_geometry | 192 | 192 | 0 | 8.1202 | 2.8977 | 31.4745 | 87.5124 | 4.5780 |
| v81_strict_configuration | 192 | 0 | 192 | unavailable | unavailable | unavailable | unavailable | unavailable |
| v81_strict_dma_id | 192 | 0 | 192 | unavailable | unavailable | unavailable | unavailable | unavailable |
| v81_strict_geometry | 192 | 0 | 192 | unavailable | unavailable | unavailable | unavailable | unavailable |
| v81_strict_group_scale_lanes | 96 | 0 | 96 | unavailable | unavailable | unavailable | unavailable | unavailable |
| v81_strict_shape | 192 | 192 | 0 | 9.8050 | 3.7167 | 54.4156 | 83.1332 | 3.8010 |

## Architecture and arithmetic modes

Product-table capacity is RF*2^(8-W) per bank times eligible integer activation-residency factor. Generation is row-groups*sum(bank span*(2^(W-2)+1)). Counts use physical YS for compute but only active R rows for activation transfers. Scale preload is once per matmul, not once per activation-row group. Packed-read work accounts for source-word and destination-bank word boundaries. Output DMA uses row-ordered 32-bit words.

The base selection/DMA stage uses a single global work regression per memory+source cohort. Two-buffer reservation/release, ordered source credits and cold/warm memory effects are represented through work/credit/bank features; this is not an exact reproduction of their arbitration. Group engine service is an independent concurrency roof: fragment_vectors*ceil(YS/scalers)+initializations, plus pipeline drain. It is maxed against base selection/memory, never added as fully serial extra work. Reduced-lane labels are withheld from combined-stage fitting, so lane-sharing predictions test the structural service bound. FIFO depths8, <4 issue-credit guard, initialization priority and RR scheduling justify the bound but burstiness and phase interference remain estimator limitations.

Unscaled rounded accumulation adds a registered final subtotal drain per K window intrinsically. Rocket memory-phase effects can amplify that difference, as established in prior controlled evidence; no claim that exact/rounded total cycles are identical. Full-parallel group-rounded arithmetic retains scheduling boundaries. Pipeline depths are not inferred from achieved clock timing.

Exclusive total is load_x + generate_brams + load_w_and_select + store_o. Overlapping load_w/select diagnostics are retained as measurements and are not summed or claimed independently predicted. Native reset/configuration/residue is predicted and reported separately as boundary_total_cycles. Rocket mm_magic, deterministic TL1/TL6 and historical/frozen source cohorts have independent fitted coefficients; no cross-profile substitution.

## Coverage and limitations

Measured families cover FP32 W2/W4/W8 ID8/16 exact/rounded and deferred group scales where present; shared lanes1/2 measured only B8/RF4/YS4/ID8 rounded. Native INT8/FP32 ternary data covers R1/4 and the new YS1 geometries. Legacy INT16/FP16 event-simulator semantics/API are retained and regression checked, but no compatible timing campaign for those activation types was recovered from the requested sources. New V1 estimates for them require explicit extrapolation; no validation claim. Group-size variations and tails exist mainly in controlled TL6 tests; unknown operand hashes remain diagnostic holdouts, not calibration labels. INT group scaling and non-FP32 rounded arithmetic are rejected. Optional early-release/burst/zero-skip/flexible-banking architectures are outside the calibrated scope.

Architectural floors are necessary-work approximations rather than a complete bounded-FIFO controller simulator. Warm-cache/interconnect phase and data-dependent special-value paths are not simulated. Latency/bandwidth overrides are explicit extrapolations. Work-count generation errors, if any, appear in per-stage tables rather than being patched with shape constants. No acceptance tolerances or feature selection were tuned after reading results.

The 280 NaNs and cancellation failures in the original numerical investigation remain archived, unmodified. Numerical-only tables have no performance targets and are audited as such; they are not discarded for being unfavorable. This performance investigation makes no new model arithmetic-accuracy claim.

## Worst cases

- strict_configuration: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K1024 N2048 W4, scale=False, lanes=2: 253.967% (measured 283308, predicted 1002817). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_geometry: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K1024 N2048 W4, scale=False, lanes=2: 253.967% (measured 283308, predicted 1002817). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_configuration: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K2048 N1024 W4, scale=False, lanes=2: 253.384% (measured 283974, predicted 1003519). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_geometry: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K2048 N1024 W4, scale=False, lanes=2: 253.384% (measured 283974, predicted 1003519). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_configuration: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K1024 N1024 W4, scale=False, lanes=2: 251.554% (measured 143020, predicted 502792). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_geometry: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K1024 N1024 W4, scale=False, lanes=2: 251.554% (measured 143020, predicted 502792). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_configuration: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K1024 N2048 W4, scale=True, lanes=2: 234.565% (measured 299737, predicted 1002815). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_geometry: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K1024 N2048 W4, scale=True, lanes=2: 234.565% (measured 299737, predicted 1002815). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_group_scale_lanes: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K1024 N2048 W4, scale=True, lanes=2: 234.565% (measured 299737, predicted 1002815). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_configuration: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K2048 N1024 W4, scale=True, lanes=2: 234.014% (measured 300441, predicted 1003515). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_geometry: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K2048 N1024 W4, scale=True, lanes=2: 234.014% (measured 300441, predicted 1003515). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.
- strict_group_scale_lanes: tilelink_latency6/frozen_v1, B16/RF4/YS2/ID8, R4 K2048 N1024 W4, scale=True, lanes=2: 234.014% (measured 300441, predicted 1003515). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.

Reproduction: python3 workflow.py under the prepared environment, or launch.py for fully detached execution. See README.md, PROTOCOL.json, source_branches.json, source_manifest.json, split_manifest.json and fold_audit.csv. Ordinary predictions use only Model.py and Python standard library.
