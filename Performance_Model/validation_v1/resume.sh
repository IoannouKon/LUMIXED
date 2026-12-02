#!/bin/bash
set -eu
cy=/home/kioannou/Projects/chipyard-workspace/chipyard
export PATH="$cy/.conda-env/bin:$PATH"
export LD_LIBRARY_PATH="$cy/.conda-env/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="/home/kioannou/ku-matched-build/py:$cy/generators/LUMIXED/verification/YOSYS_MULTIPLIER_DSE/cache/plotting${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR=/home/kioannou/lumixed-model-v1-build/matplotlib
export GIT_TERMINAL_PROMPT=0
export GCM_INTERACTIVE=Never
exec "$cy/.conda-env/bin/python3" -u /mnt/e/Storage/ChipyardSetup/LUMIXED-model-v1/Performance_Model/validation_v1/workflow.py
