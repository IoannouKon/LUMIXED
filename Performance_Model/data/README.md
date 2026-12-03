# Retained calibration inputs

These two CSVs are byte-identical copies of the historical measurements used by
the existing v8.1 model. They contain 120 group-scaled and 120 unscaled exact
FP32 projection measurements. This migration adds no measurements, changes no
calibration coefficients and does not adopt the later research estimator.

`Model.py --validate --chipyard <checkout>` reads these files under
`<checkout>/generators/LUMIXED/Performance_Model/data/`. Ordinary predictions
continue to use the embedded calibration and need no CSV files.

| Retained file | Original path | SHA-256 |
|---|---|---|
| `QWEN_RESULTS_GROUP_SCALED/matmul_stage_cycles.csv` | `verification/QWEN_RESULTS_GROUP_SCALED/matmul_stage_cycles.csv` | `177bce7018f7612c8bdbc48c8ebc8a7d16cdbb8e4c502838b2f230baffb6ee77` |
| `QWEN_RESULTS_UNSCALED/matmul_stage_cycles.csv` | `verification/QWEN_RESULTS_UNSCALED/matmul_stage_cycles.csv` | `dbe355784e6157d1933923c7f4e1b0cd1f384021a6e457632054753d715f7423` |

The immutable source is LUMIXED commit
[`a25e23bb76bc3401ea988ce49b943d720829cb90`](https://github.com/IoannouKon/LUMIXED/tree/a25e23bb76bc3401ea988ce49b943d720829cb90).
`provenance.json` records each original path, source URL, byte count and hash.
The original logs and complete experimental archives remain at that pin.
Historical paths inside the embedded calibration metadata are preserved as
provenance; new calibration exports record the retained CSV locations.
