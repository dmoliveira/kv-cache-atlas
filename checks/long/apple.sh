#!/bin/bash
set -eu
p=/Applications/oMLX.app/Contents/Resources/Python
export HF_HUB_OFFLINE=1
export PYTHONPATH="$p/framework-mlx-base/lib/python3.11/site-packages"
exec "$p/cpython-3.11/bin/python3" -B "$(dirname "$0")/run.py" mlx "$@"
