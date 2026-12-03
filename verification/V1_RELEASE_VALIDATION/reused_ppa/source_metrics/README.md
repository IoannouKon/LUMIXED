# Retained PPA summary inputs

These CSVs are byte-identical copies of the rounded ID8 sweep summaries from
LUMIXED commit
[`a25e23bb76bc3401ea988ce49b943d720829cb90`](https://github.com/IoannouKon/LUMIXED/tree/a25e23bb76bc3401ea988ce49b943d720829cb90).
Their original locations were
`Hardware_Estimation/Rounded_Pipelined_ID8_Sweep/results.csv` and
`Hardware_Estimation/Rounded_Scaled_ID8_Sweep/results.csv`.

`ppa_audit.py` reads these retained summaries and selects B8/RF4/YS4/ID8 for
rounded scaling OFF and ON. The complete original four-row summaries are kept;
no values or rows were edited. `provenance.json` records the source commit,
original paths, source URLs and hashes.

This changes only the CSV lookup location. Archived measurements, timing
limitations and the original prepared-host RTL/report dependencies remain
unchanged. No new synthesis or routing is implied. Previously generated
validation manifests retain their original historical paths; a future
finalization records the new retained paths while preserving the CSV hashes.
