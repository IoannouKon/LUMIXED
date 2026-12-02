#!/bin/bash
set -eu
cy=/home/kioannou/Projects/chipyard-workspace/chipyard
export PATH="$cy/.conda-env/bin:$PATH"
export JAVA_HOME="$cy/.conda-env"
export LD_LIBRARY_PATH="$cy/.conda-env/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="/home/kioannou/ku-matched-build/py:$cy/generators/LUMIXED/verification/YOSYS_MULTIPLIER_DSE/cache/plotting${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR=/home/kioannou/ku-configuration-sweep-build/matplotlib
export GIT_TERMINAL_PROMPT=0
export GCM_INTERACTIVE=Never
unset JAVA_TOOL_OPTIONS
exec "$cy/.conda-env/bin/python3" -u /mnt/e/Storage/ChipyardSetup/LUMIXED-ku-config-sweep/research/KU_LEUVEN_CONFIGURATION_SWEEP/sweep.py
