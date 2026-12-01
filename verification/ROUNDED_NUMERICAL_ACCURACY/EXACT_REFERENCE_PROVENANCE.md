# Exact-reference provenance

No new exact-accumulation RTL simulations were executed for this investigation or its finalization.

| Evidence population | Exact reference bytes | Exact RTL corroboration |
|---|---|---|
| 120 main rounded cases | Reused expected.bin from existing QWEN_RESULTS_GROUP_SCALED / QWEN_RESULTS_UNSCALED archives; original Python mathematical reference | Each expected.bin was compared byte-for-byte with output.bin from its archived exact-RTL run: 120/120 identical |
| 11 supplementary full-SoC rounded cases | Same archived exact verification datasets | Existing archived exact RTL; the supplementary SoC executions themselves use rounded mode |
| 8 direct smoke + 2 earlier SoC smoke cases | Python arbitrary-precision integer reference with final FP32 RNE | No newly executed exact RTL |
| 6 native-input replays | Python arbitrary-precision reference recomputed from captured activation/weight/scale bytes | No newly executed exact RTL; llama.cpp output is provenance, not this exact baseline |
| 72 original stress cases | Python arbitrary-precision integer sums/group scaling followed by final FP32 RNE | No newly executed exact RTL |
| 6 focused root-cause cases | Same Python exact reference, computed from the new adversarial bytes | No newly executed exact RTL |

The 120 archived pairs are documented individually in archive_audit/exact_reference_provenance.csv, with source archive, expected/output member names and reference SHA-256. Per-case metadata preserves operand hashes and configuration provenance. Reusing an archived Python expected file and confirming identical existing exact-RTL output must not be described as running a new exact simulator.

The finite Python reference uses activation units of 2^-149; deferred FP16 group scaling extends the exact sum to units of 2^-173. Final rounding uses frozen reference_sources/prepare_test_vectors.py. Original archived reference-generation source paths remain in archived_exact_provenance.json.

Rounded correctness is a different check: observed ordered FP32 ADD/FMA updates are independently replayed and compared to RTL writes, with operand-derived subtotal checks. Matching that ordered contract does not establish equality to the exact mathematical output. In particular, all 280 original NaN outputs have finite zero exact references.
