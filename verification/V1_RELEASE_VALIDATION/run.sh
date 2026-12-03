#!/usr/bin/env bash
set -euo pipefail
PYTHON=${LUMIXED_PYTHON:-/home/kioannou/chipyard_1.13.0/.conda-env/bin/python}
exec "$PYTHON" -B "$(cd "$(dirname "$0")" && pwd)/run.py" "$@"
