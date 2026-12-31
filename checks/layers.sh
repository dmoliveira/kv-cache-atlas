#!/bin/bash
cd "$(dirname "$0")"
p=/Applications/oMLX.app/Contents/Resources/Python
export PYTHONDONTWRITEBYTECODE=1
export HF_HUB_OFFLINE=1
"$p/cpython-3.11/bin/python3" -B layers.py
