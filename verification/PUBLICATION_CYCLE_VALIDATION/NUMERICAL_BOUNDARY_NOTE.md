# Numerical sensitivity to the memory/retirement boundary

## Finding

All 120 Rocket cases pass independent FP32 retirement arithmetic replay with zero mismatches. Output hashes match the accelerator-only numerical archive in 110 cases. The ten exceptions are all five scaled W8 projections on B8/RF8/YS2 and B16/RF4/YS2. Their original and new outputs, metrics and retirement traces are preserved; no numerical tolerance or archived result was changed.

## Cause established from existing traces

GroupScaleEngine.scala connects per-bank fragment FIFOs through an RRArbiter. Different bank arrival/queue availability under Rocket versus ordered six-cycle TileLink memory changes arbitration and the per-output retirement order. Rounded accumulation uses FP32 FMA in that actual order. FP32 addition/FMA accumulation is non-associative.

For every affected output, comparison of the complete recorded traces verifies the same fragment-operand multiset, but different ordered sequences. A zero-delta initialization token carries a timing-dependent finite scale sideband. Its scale is mathematically immaterial; the analysis verifies zero delta and finite scales before normalizing only that initializer sideband. Every raw token remains archived, including these sidebands. No nonzero fragment or unfavorable output is removed.

Thus both boundaries sum the same exact mathematical fragment products, but round them in different orders. Independent replay matches every observed Rocket FMA step and final output bit pattern. This supports arithmetic correctness for the observed operations and localizes the cross-boundary discrepancy to ordering. It does not by itself independently re-derive every fragment from original activations/weights; original fragment/reference checks and provenance remain in the numerical archive.

## Measured differences

The following comparison is Rocket rounded versus the archived direct-TileLink rounded result, not versus exact accumulation. Numerical deviation versus the exact reference is separately included in rounded_publication_cycles.csv and each raw numerical.json.

| Case | Changed output elements | Max abs vs direct TL | Relative L2 vs direct TL | Max ULP |
|---|---:|---:|---:|---:|
| B8_RF8_YS2_ID8_scaled_W8_DOWN | 2883 / 4096 | 5.7220459e-05 | 2.90004228e-07 | 7168 |
| B8_RF8_YS2_ID8_scaled_W8_GATE_UP | 3273 / 12288 | 2.28881836e-05 | 1.32001218e-07 | 6144 |
| B8_RF8_YS2_ID8_scaled_W8_K_V | 1219 / 4096 | 1.90734863e-05 | 1.3794437e-07 | 512 |
| B8_RF8_YS2_ID8_scaled_W8_O | 2194 / 4096 | 3.05175781e-05 | 2.20224615e-07 | 1024 |
| B8_RF8_YS2_ID8_scaled_W8_Q | 2223 / 8192 | 2.28881836e-05 | 1.32117246e-07 | 6144 |
| B16_RF4_YS2_ID8_scaled_W8_DOWN | 3091 / 4096 | 7.2479248e-05 | 3.48454046e-07 | 4096 |
| B16_RF4_YS2_ID8_scaled_W8_GATE_UP | 3921 / 12288 | 3.05175781e-05 | 1.59253846e-07 | 8192 |
| B16_RF4_YS2_ID8_scaled_W8_K_V | 1401 / 4096 | 3.05175781e-05 | 1.7015271e-07 | 384 |
| B16_RF4_YS2_ID8_scaled_W8_O | 2449 / 4096 | 4.57763672e-05 | 2.74863242e-07 | 1536 |
| B16_RF4_YS2_ID8_scaled_W8_Q | 2617 / 8192 | 2.28881836e-05 | 1.60863677e-07 | 3072 |

All affected outputs are finite; no new unexpected NaN or Inf is present in the 120 projection cases. The 280 NaNs and cancellation failures in the original numerical stress study remain preserved and are not superseded by this bounded projection workload.

## Publication recommendation

Report numerical results with their memory model and actual fragment retirement trace. State zero bit mismatches for independent replay of observed rounded arithmetic, not bit-invariant output across arbitrary DMA timing. Do not treat the accelerator-only numerical archive as a byte-identical Rocket output oracle for these ten cases. Use the new Rocket numerical metrics when presenting the Rocket cycle dataset.

This existing order sensitivity is not evidence of an incorrect FP32 FMA or loss/duplication of fragments in the compared runs. No production RTL defect requiring a patch was identified here, and no RTL was changed. Enforcing an invariant order would be a separate architectural decision outside this publication-validation task.
