# Gemmini publication validation

Start with [RESULTS.md](RESULTS.md) and completion_summary.json. Scripts prepare, resume, verify and finalize real Verilator measurements. No Vivado action is included.

Raw evidence: /var/tmp/lumixed-jsa-finalization-20261201/raw

Reproduce/resume: `bash run_all.sh start`. Package only a complete validated sweep: `/home/kioannou/chipyard_1.13.0/.conda-env/bin/python finalize.py --package`.

Reproduction requirements and dependency qualifications: [REPRODUCE.md](REPRODUCE.md). The independent post-run audit is in publication_review.json; review_publication.py recomputes references without launching simulations.
