# Python performance model

[Model.py](Model.py) estimates **accelerator controller-active cycles** without
building RTL. The version shipped here is **v8.1**, an empirical FP32 predictor
with embedded calibration, plus the retained v7 INT16/FP16 event model. Python
3.10+ and the standard library are sufficient for ordinary predictions.

Use it to inspect stage costs and approximate changes within its documented
domain. It does not predict numerical output values, physical execution time,
FPGA resources, or energy, and it does not simulate TileLink/cache timing
cycle by cycle.

## Quick prediction

Run these commands from the **LUMIXED repository root**; Chipyard is not needed
for this step:

```bash
# FP32 activations, signed W8, group scaling OFF
python3 Performance_Model/Model.py \
  --r 4 --k 1024 --n 2048 --b 8 --rf 8 --ys 2 --id 8 --w 8 --scale off

# Same geometry, signed W4, deferred FP16 group scaling with G=32
python3 Performance_Model/Model.py \
  --r 4 --k 1024 --n 2048 --b 8 --rf 8 --ys 2 --id 8 --w 4 \
  --scale on --group-size 32
```

The command prints JSON. Start with `total_cycles`, `predicted_stages`,
`prediction_status`, and `model_version`. The model does **not** read
`Config.scala`; supply the parameters for the configuration being considered.

| Argument | Meaning |
|---|---|
| `--r`, `--k`, `--n` | Actual matrix dimensions: X[R,K] × W[K,N] |
| `--b`, `--rf`, `--ys` | Banks per row, product-table capacity factor, parallel rows |
| `--id` | Shared DMA source-slot setting |
| `--w` | Signed weight precision: 8, 4, or 2 bits |
| `--scale` | Group scaling `off` or deferred FP16 scaling `on` |

### Python API

From the repository root, the direct FP32 interface uses named parameters:

```python
from Performance_Model.Model import predict

result = predict(
    r=4, k=1024, n=2048,
    b=8, rf=8, ys=2, ids=8, w=8,
    scaled=False,
)
print(result["total_cycles"])
print(result["predicted_stages"])
print(result["prediction_status"])
```

The four exclusive stages are:

```text
total_cycles = load_x + generate_brams + load_w_and_select + store_o
```

Weight prefetch can overlap generation and selection. Its separate hardware
activity counter and the selection counter must not be added to this exclusive
stage total. Scaled-mode preload is
included in `load_x`. Generation is computed analytically; the other stages use
fitted coefficients, with a dense-selection lower bound. See the
[implementation](Model.py) for the returned metadata and feature definitions.

## Calibration domain and arithmetic provenance

The embedded FP32 calibration uses **240 historical exact-accumulation
measurements**: 120 scaled and 120 unscaled. They are the earlier synthetic
Qwen-shaped Rocket/mm_magic projection campaign, preserved in the
[pinned benchmark guide](https://github.com/IoannouKon/LUMIXED/blob/a25e23bb76bc3401ea988ce49b943d720829cb90/verification/README.md)
and the [retained CSV provenance](data/README.md).

**This model has no exact-versus-rounded accumulation selector.** Its historical
calibration must not be presented as validation of the later rounded V1
controller. `--scale on` selects group scaling; it does not select rounded
accumulation or reproduce an observed FP32 retirement order.

| Property | Represented in the FP32 calibration |
|---|---|
| Arithmetic | FP32 activations, signed W8/W4/W2, exact accumulation and final FP32 rounding |
| Actual rows | R=4 |
| Geometry B/RF/YS | 4/4/4, 8/4/4, 8/8/2, 16/4/2 |
| DMA setting | ID8 or ID16; 64-bit DMA, two weight buffers |
| Output storage and scheduling | SRAM outputs, fixed bank grouping, dense selection; zero skipping, weight bursts and early release disabled |
| Group scaling | OFF, or deferred finite FP16 scales; G32 for W8/W4, G64 for W2; one scaler per YS row |
| Memory environment | Archived Rocket/mm_magic service, not physical DDR |

The five measured K×N shapes are Q 1024×2048, K/V 1024×1024, O 2048×1024,
Gate/Up 1024×3072, and Down 3072×1024. They are projection measurements,
not full-model inference.

Default guards require a calibrated configuration, R=4, and K/N within the
calibration's bounds, currently 1024–3072. **An `in-domain` status is a range
check, not proof that the requested shape was measured.** Intermediate shapes,
tails and arbitrary workload distributions have different evidence from the
five archived cases.

Unknown configurations, out-of-range dimensions and noncalibrated group sizes
require `--allow-extrapolation` or `allow_extrapolation=True`. This permits a
fallback estimate; it does not validate the new operating point. Structural
checks such as `YS <= R` still apply. The model cannot select aligned group
scaling or a different FP32 memory system through this switch.

## Historical v8.1 accuracy

The [archived v8.1 evaluation](https://github.com/IoannouKon/LUMIXED/blob/a25e23bb76bc3401ea988ce49b943d720829cb90/Performance_Model/README.md)
reports the following grouped cross-validation results on those 240 rows.
MAPE is the mean of `100 × abs(predicted − measured) / measured`, with each
case weighted equally. It measures cycle prediction error, not arithmetic
accuracy or accelerator speedup.

| Holdout | Training/test rows per fold | v8.1 MAPE | Interpretation |
|---|---|---:|---|
| Shape: 5 folds | 192 / 48 | 2.830% | One K/N shape withheld; the same hardware remains in training |
| Configuration: 8 folds | 210 / 30 | 5.361% | One B/RF/YS/ID withheld; the same geometry remains at the other ID |
| Geometry: 4 folds | 180 / 60 | 8.051% | One B/RF/YS withheld at both IDs |

All rows receive an out-of-fold prediction in each protocol. There are only
four distinct geometries and five shapes, with operands reused across
configurations. These are not 240 independent workload draws, nor a test of
simultaneously unseen shapes and geometries.

The shape-holdout maximum error is **32.554%**; the geometry-holdout maximum is
**42.777%**. W8 has larger mean errors than W4/W2: its shape/configuration/geometry
MAPEs are 6.674%, 12.475%, and 16.256%. The 0.975% all-data training MAPE is an
in-sample diagnostic. None of these averages is a universal error bound.

V8.1 retains the earlier known-configuration fits and adds geometry-dependent
work features to its unseen-geometry fallback. This reduced the reported
geometry MAPE from v8's 34.622% to 8.051%; extrapolation remains guarded.

### The finalized research model is separate

The later
[`research/performance-model-v1-finalization`](https://github.com/IoannouKon/LUMIXED/tree/7a2c79b363dd70eed98f2bd00c5d48e4057d5f14/Performance_Model)
at commit `7a2c79b363dd70eed98f2bd00c5d48e4057d5f14` contains the **732-measurement**
investigation, with 520 development and 212 locked holdout measurements.
Its [report](https://github.com/IoannouKon/LUMIXED/blob/7a2c79b363dd70eed98f2bd00c5d48e4057d5f14/Performance_Model/validation_v1/REPORT.md)
distinguishes source cohorts, memory profiles, arithmetic modes and prediction
coverage, including poor unseen-configuration generalization.

That model is **not the `Model.py` shipped here**. Its calibration, holdout
scores and wider evidence cannot be assigned to v8.1. Repository organization
retained the existing model and its inputs; it did not promote the research
implementation. See the [research index](../docs/research-index.md) for all pins.

## Reproduce calibration and cross-validation

Ordinary predictions use embedded coefficients and need no CSVs. The
`--validate` path reads the retained [scaled](data/QWEN_RESULTS_GROUP_SCALED/matmul_stage_cycles.csv)
and [unscaled](data/QWEN_RESULTS_UNSCALED/matmul_stage_cycles.csv) CSVs. Their
byte hashes and original paths are recorded in [provenance.json](data/provenance.json).
Historical paths inside the embedded metadata remain provenance; the loader
uses the current `Performance_Model/data/` location.

The existing calibration CLI expects a **Chipyard-style directory layout**:
`<chipyard>/generators/LUMIXED/Performance_Model/data/`. From this repository's
root, point it to the Chipyard workspace containing this checkout:

```bash
python3 Performance_Model/Model.py --validate \
  --chipyard /absolute/path/to/chipyard \
  --out /tmp/lumixed-model-v8.1-validation/calibration.json \
  --report-dir /tmp/lumixed-model-v8.1-validation \
  --include-cv-rows
```

Replace the example workspace path. This command refits the historical data,
runs the three holdouts, and writes `accuracy.json`, prediction CSVs and an
external `calibration.json`. It does not launch RTL simulation or synthesis,
change embedded coefficients, or overwrite measurement inputs. Pass
`--calibration /path/to/calibration.json` to use an exported fit for predictions.
The command's median uses the original upper-middle convention for even-sized
sets; its MAPE definition is unchanged.

The calibration's recorded benchmark revision is Chipyard
`6bffd7742b6e5e12ab08503215801ce5a31da324`. Original logs and reports remain
accessible through the [pinned archive](https://github.com/IoannouKon/LUMIXED/tree/a25e23bb76bc3401ea988ce49b943d720829cb90/verification).

## Reduced scaling lanes: analytical extrapolation

Set `--group-scale-ys` to the hardware's number of scaling lanes, from 1 to YS.
Omitting it assumes one scaler per parallel row. With scaling OFF, a valid
lane count has no effect on predicted cycles.

```bash
python3 Performance_Model/Model.py \
  --r 4 --k 1024 --n 2048 --b 8 --rf 4 --ys 4 --id 8 --w 4 \
  --scale on --group-size 32 --group-scale-ys 2 --allow-extrapolation
```

For scaled builds with fewer lanes than YS, v8.1 requires explicit extrapolation
and returns `prediction_status=EXTRAPOLATED_SHARED_SCALER` and
`sharing_validation=UNVALIDATED_CONTROLLER_ESTIMATE`. In the Python API, use
`group_scale_ys=2, allow_extrapolation=True` with `scaled=True`.

The estimate counts bank fragments, serializes their row batches, and
approximates arrivals using the calibrated combined-stage budget. It assumes
uniform arrivals and an unbounded abstract backlog; bounded FIFOs, issue
credits, round-robin ordering and bursty DMA responses are not simulated.
`estimated_added_controller_cycles` is added to `load_w_and_select` and the
total. `extra_scaler_service_cycles` describes additional service work, while
`extra_service_only_range` is an analytical envelope, not an accuracy or
confidence bound. The historical MAPE values above do not apply to this option.

The later [scaling-lane campaign is complete](https://github.com/IoannouKon/LUMIXED/blob/8d8616fd75802c56aaa75e881b008b1ac00e19bc/verification/GROUP_SCALE_LANE_EVALUATION/REPORT.md).
Its measurements have not been incorporated into this v8.1 calibration.

## Legacy INT16/FP16 callers

`compute_cycles` retains the earlier positional API. With `in_bits=32`, it
routes to the FP32 adapter and requires `activation="fp32"`; `XS` means B and
`factor` means RF. Calls with 16-bit inputs use the retained
`controller-events-v7` model, for example:

```python
from Performance_Model.Model import compute_cycles

legacy = compute_cycles(
    1, 32, 32, 16, 4, 4, 1, 8,
    factor=4, activation="fp16",
)
```

Legacy memory/trace options and their assumptions are separate from the FP32
predictor. FP32 uses two weight buffers and 64-bit DMA; unsupported legacy
options are rejected. The shared-scaler option does not add group-scaling
support to the legacy INT16/FP16 path.
