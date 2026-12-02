# LUMIXED V1 Python performance estimator

`Model.py` is self-contained and uses the Python 3.10+ standard library for ordinary predictions. It retains the original INT16/FP16 event simulator and legacy `compute_cycles` signature. The V1 estimator uses RTL work counts and global stage coefficients separated by memory profile and source cohort. It is **not cycle exact**.

## Python API

```python
from Performance_Model.Model import predict, compute_cycles

# Frozen V1 Rocket/mm_magic, FP32 x W8, deferred FP16 group scales.
p = predict(4, 3072, 1024, 8, 4, 4, 8, 8,
            scaled=True, rounded_accumulation=True, group_scale_ys=1)
print(p['total_cycles'], p['predicted_stages'], p['prediction_status'])

# New R=1 banking geometry, native deterministic TileLink environment.
p = predict(1, 1024, 2048, 16, 8, 1, 8, 2,
            activation='int8', memory_profile='tilelink_latency1')

# ID16: specify it directly; it is not substituted with ID8 calibration.
p = predict(4, 2048, 1024, 8, 8, 2, 16, 4,
            rounded_accumulation=True)

# Existing INT16/FP16 API retains the original event-simulator behavior/options.
p = compute_cycles(4, 64, 32, 16, 8, 8, 2, 8,
                   factor=4, activation='fp16', memory_profile='uniform')
```

A held-out or unmeasured family/shape requires `allow_extrapolation=True`. Check status rather than assuming the examples are all in the development calibration set. `calibration=` accepts the generated V1 dictionary/JSON; explicit historical v8 dictionaries retain their original FP32 predictor behavior.

CLI:

```bash
python3 Performance_Model/Model.py --r 4 --k 3072 --n 1024 --b 8 --rf 4 --ys 4 --id 8 --w 8 --scale on --rounded --group-scale-ys 1 --allow-extrapolation
python3 Performance_Model/Model.py --r 1 --k 1024 --n 2048 --b 32 --rf 4 --ys 1 --id 8 --w 2 --activation int8 --memory-profile tilelink_latency1 --allow-extrapolation
```

## Architecture and accounting

The model derives precision-dependent activation residency, row groups, K windows, packed activation/weight reads, LUT generation, scale preloads, dense selection, group-fragment row batches and output word transfers. Only active rows are loaded; compute resources use physical YS. Scale data is preloaded once per matmul. The two-buffer weight producer overlaps table generation/selection. Per-memory/source global regression represents effective DMA and buffer costs; explicit work/ID features do not simulate all interconnect/cache arbitration.

Shared scaling is a concurrent resource limit: `max(base combined stage, fragment service + drain)`. Fragment work is **not** added as completely serialized extra work. Reduced-lane combined-stage measurements are not used to fit the base combined predictor. Unscaled rounded mode has an intrinsic extra final retirement register per window; mm_magic phase effects can additionally alter exposed waiting. Group-rounded full-parallel mode retains the scale engine's schedule registers. The model approximates bounded FIFO credits and RR bursts; it does not claim cycle-accurate FIFO or cache replay.

`total_cycles = load_x + generate_brams + load_w_and_select + store_o` uses exclusive PC stages. `boundary_residue_cycles` and `boundary_total_cycles` expose native reset/setup/controller residue separately. Overlapping weight-load/selection counters are retained in the dataset but never added. `rocket_mm_magic`, `tilelink_latency1` and `tilelink_latency6` have separate coefficients, and `historical_v81` is separate from `frozen_v1`. Historical archive classes/ELFs were not proven identical to V1; those records are not relabeled as same-build exact-versus-rounded evidence.

## Coverage and limitations

- Measured FP32 families: ID8/16, W2/4/8, exact/rounded, scaling OFF/deferred ON, group-size variations where controlled evidence exists.
- Scaling lanes1/2 measured only for B8/RF4/YS4/ID8, rounded FP32 with deferred scales. Lanes4 baseline is reused, not duplicated.
- Native INT8/FP32 ternary families: R1/4, original B8/RF8/YS2 and B8/RF4/YS4, plus B16/RF8/YS1 and B32/RF4/YS1 where actually run. No FP32 B32/RF4/YS1 or INT8 W4/W8 validation is claimed.
- INT16/FP16 legacy API remains supported and regression checked. The requested sources contain no compatible new timing campaign for those formats. The new V1 estimator can extrapolate their work counts explicitly, but that is not numerical timing validation.
- Unmeasured geometries, row counts, tails, group sizes, arithmetic/memory combinations and custom latency/bandwidth are extrapolations. Explicit memory/source cohorts without training evidence are unsupported.
- INT group scaling and rounded accumulation outside FP32 are rejected. Two weight buffers and 64-bit DMA are required. Early release, DMA bursts, flexible grouping and zero-weight skipping are outside this model's calibrated scope.

`MEASURED_PARAMETER_DOMAIN` identifies an observed parameter-and-shape family in development data, not a universal error guarantee. `EXTRAPOLATED` identifies an unmeasured combination. Predictions cannot prove arithmetic equivalence or PPA.

## Validation and reproduction

The complete evidence is under [validation_v1/](validation_v1/). Read [REPORT.md](validation_v1/REPORT.md), `accuracy_objectives.json`, `accuracy_summary.csv`, `stage_errors.csv`, `worst_cases.csv`, `fold_audit.csv` and `dataset_audit.json` for actual errors and coverage. Do not copy v8.1's old accuracy claims to this estimator.

The original 240 archived measurements are recovered directly from main and evaluated first with the unchanged v8.1 code. All seven requested research branches are retrieved and audited. KU Leuven/Gemmini rows are never calibration targets. Reused baseline/weighted tables are deduplicated or excluded in favor of canonical measurements. Numerical-only stress evidence, including the 280 NaNs and cancellation failures, remains in its original branch and is not changed.

Locked holdout groups are selected deterministically from connected components sharing activation OR weight hashes before fitting. Related exact/rounded/scaled runs, row subsets and reused operands stay together. Coefficients in this file exclude all locked targets. Cross-validation purges overlapping operand components from training; unsupported folds remain explicit. Marginal geometry/configuration/R/lane holdouts may lose almost all compatible data because the sweeps reuse inputs. Combined unseen-shape/geometry tests provide additional evidence where feasible. Original v8.1 CV is reproduced separately with its original conditional same-operand protocol; it is not equivalent to strict independent holdouts.

Accuracy objectives (3% shape, 5% configuration/geometry) are reported rather than enforced by excluding errors, changing tolerances or tuning after seeing results. There is one fixed feature basis and ridge setting. No measured-cycle tables or workload-specific corrections are embedded. Coverage metadata stores parameter families/shapes without cycle values.

To reproduce, use the standard-library model plus NumPy/Matplotlib for validation/plots and the local Git clones referenced in `validation_v1/collect.py`. Execute `python3 Performance_Model/validation_v1/workflow.py` in the documented prepared WSL environment, or use `launch.py` for detached/resumable execution. This collects archived CSVs, calibrates, cross-validates, runs regression tests, exports SVG/PDF/PNG and publishes compact evidence only after structural validation. It does not invoke Verilator, Vivado or modify RTL. Raw branch exports, fold caches and logs remain under `/home/kioannou/lumixed-model-v1-build`.

Unit tests: `python3 Performance_Model/validation_v1/test_model_v1.py`. Ordinary prediction requires neither Git nor the archived datasets after calibration has been embedded.
