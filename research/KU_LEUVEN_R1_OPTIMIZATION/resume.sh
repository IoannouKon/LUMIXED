#!/bin/bash
set -eu
cy=/home/kioannou/Projects/chipyard-workspace/chipyard
export PATH="$cy/generators/LUMIXED/verification/MIXED_WIDTH_V1/cache/firtool-1.75.0/bin:$cy/.conda-env/bin:$PATH"
export LD_LIBRARY_PATH="$cy/.conda-env/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export JAVA_TOOL_OPTIONS='-Xmx768m -Xss8M -XX:ActiveProcessorCount=2'
export PYTHONPATH="/home/kioannou/ku-matched-build/py:/home/kioannou/Projects/chipyard-workspace/chipyard/generators/LUMIXED/verification/YOSYS_MULTIPLIER_DSE/cache/plotting${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "$cy/.conda-env/bin/python3" -u /mnt/e/Storage/ChipyardSetup/LUMIXED-ku-r1/research/KU_LEUVEN_R1_OPTIMIZATION/sweep.py
