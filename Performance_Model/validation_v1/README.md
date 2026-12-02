# Validation workflow

Execute `python3 launch.py` from WSL to launch detached, or `bash resume.sh` to reproduce in the prepared environment. No hardware simulation or synthesis is invoked. Main implementation and API documentation are in the parent directory.

`collect.py` retrieves/audits the seven pinned research branches plus original240 from main; `workflow.py` fixes protocol, scores unchanged v8.1 first, calibrates global work features per profile/cohort, runs leakage-purged CV and locked holdout, executes regression tests and writes publication evidence. Expensive fold results are cached by complete data/protocol/script/model fingerprint. Completed validated folds are reused on resume. No locked targets are used for embedded coefficients.

Local logs, source exports, fold caches and publication metadata: `/home/kioannou/lumixed-model-v1-build`. The process writes status.json and workflow.log, then automatically commits/pushes `research/performance-model-v1-finalization` after data/structural/unit checks. Accuracy objectives do not suppress unfavorable results. No main merge or RTL changes.

Generated files include unified_measurements.csv, source_branches.json, dataset_audit.json, exclusions.csv, deduplicated_aliases.csv, source_manifest.json, PROTOCOL.json, split_manifest.json, calibration.json, predicted_vs_measured.csv, cross_validation_predictions.csv, fold_audit.csv, old_v81_predictions.csv, old_v81_original_cross_validation.csv, old_v81_accuracy.json, accuracy_summary.csv, accuracy_objectives.json, stage_errors.csv, worst_cases.csv, design_space_examples.csv, unit_tests.json, completion_validation.json, REPORT.md, PUBLICATION_REVIEW.json and figures in SVG/PDF/PNG.

`collect.py` and resume.sh declare all prepared-machine paths explicitly. On another host, reconstruct the pinned branches/tooling from source_branches.json and replace these local roots. Ordinary calibrated predictions need only Model.py and Python's standard library.
