#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p logs
printf '%s\n' "$@" | xargs -r -P2 -n 1 sh -c '
  blender -b -t 1 --factory-startup --python-exit-code 1 -P produce.py -- "$1" > "logs/$1.log" 2>&1 ||
    { echo "Failed $1. See logs/$1.log" >&2; exit 1; }
' worker
