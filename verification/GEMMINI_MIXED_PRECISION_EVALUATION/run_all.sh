#!/usr/bin/env bash
set -euo pipefail
ROOT=${LUMIXED_MIXED_ROOT:-/var/tmp/lumixed-gemmini-mixed-20261202}
E="$ROOT/lumixed/verification/GEMMINI_MIXED_PRECISION_EVALUATION"
PY=/home/kioannou/chipyard_1.13.0/.conda-env/bin/python
case "${1:-status}" in
 start|resume)
  if [ -f "$ROOT/workflow.pid" ] && kill -0 "$(cat "$ROOT/workflow.pid")" 2>/dev/null && grep -zq -- "$E/pipeline.py" "/proc/$(cat "$ROOT/workflow.pid")/cmdline"; then
   echo "Existing worker PID $(cat "$ROOT/workflow.pid")"; exit 0
  fi
  mkdir -p "$ROOT/logs"
  nohup setsid taskset -c 6,18 nice -n 10 "$PY" -B "$E/pipeline.py" >> "$ROOT/logs/workflow.log" 2>&1 < /dev/null &
  echo "$!" > "$ROOT/workflow.pid"
  echo "Started PID $!; log: $ROOT/logs/workflow.log"
  ;;
 status) cat "$E/status.json" ;;
 finalize) "$PY" -B "$E/report.py" --package ;;
 *) echo 'Usage: run_all.sh start|resume|status|finalize'; exit 2 ;;
esac
