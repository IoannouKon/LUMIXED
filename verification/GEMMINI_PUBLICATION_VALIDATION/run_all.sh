#!/usr/bin/env bash
set -euo pipefail
export LUMIXED_JSA_ROOT="${LUMIXED_JSA_ROOT:-/var/tmp/lumixed-jsa-finalization-20261201}"
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export TMPDIR="$LUMIXED_JSA_ROOT/cache/tmp"
export MPLCONFIGDIR="$LUMIXED_JSA_ROOT/cache/matplotlib"
DIR="$LUMIXED_JSA_ROOT/lumixed/verification/GEMMINI_PUBLICATION_VALIDATION"
PY=/home/kioannou/chipyard_1.13.0/.conda-env/bin/python
mkdir -p "$TMPDIR" "$MPLCONFIGDIR"
case "${1:-start}" in
 start|resume)
  "$PY" - "$DIR" <<'PY'
import json,os,pathlib,subprocess,sys
p=pathlib.Path(sys.argv[1]);root=p.parents[2];root=pathlib.Path(os.environ['LUMIXED_JSA_ROOT'])
for name in ['representative_smoke.json','reference_selftests.json']:
 assert json.loads((p/name).read_text())['result']=='PASS',name+' gate not passed'
pidfile=root/'runner.pid'
if pidfile.exists():
 pid=int(pidfile.read_text());cmd=pathlib.Path(f'/proc/{pid}/cmdline')
 if cmd.exists() and (b'run_sweep.py' in cmd.read_bytes() or b'run_all.sh' in cmd.read_bytes()):raise SystemExit(f'Already active PID {pid}')
with (root/'logs/sweep.log').open('ab',buffering=0) as f:
 child=subprocess.Popen(['bash',str(p/'run_all.sh'),'worker'],cwd=root,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
pidfile.write_text(str(child.pid)+'\n');print(f'Started detached PID {child.pid}; log {root}/logs/sweep.log')
PY
 ;;
 worker)
  "$PY" "$DIR/prepare.py" >> "$LUMIXED_JSA_ROOT/logs/prepare.log" 2>&1
  exec "$PY" -u "$DIR/run_sweep.py"
 ;;
 status)
  cat "$LUMIXED_JSA_ROOT/runner.pid" 2>/dev/null || true
  cat "$DIR/status.json" 2>/dev/null || true
  ;;
 finalize) exec "$PY" "$DIR/finalize.py" --package ;;
 *) echo 'Usage: run_all.sh start|resume|status|finalize' >&2; exit 2 ;;
esac
