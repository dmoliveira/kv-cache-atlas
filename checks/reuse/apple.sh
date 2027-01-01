#!/bin/bash
set -eu
p=/Applications/oMLX.app/Contents/Resources/Python
export PYTHONPATH="$p/framework-mlx-base/lib/python3.11/site-packages"
runner=measure_reuse.py
if [[ ${1:-} == --qa ]]; then
  shift
  runner=measure_qa.py
fi
if [[ ${1:-} == --move ]]; then
  shift
  runner=move.py
fi
if [[ ${1:-} == --depth ]]; then
  shift
  runner=measure_depth.py
fi
if [[ ${1:-} == --seeds ]]; then
  shift
  runner=measure_seed_lookups.py
fi
if [[ ${1:-} == --budget ]]; then
  shift
  runner=measure_budget.py
fi
exec "$p/cpython-3.11/bin/python3" -B "$(dirname "$0")/$runner" "$@"
