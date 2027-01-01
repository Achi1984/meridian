#!/bin/sh
set -eu
export PYTHONPATH="../qt61-80:../qt41-60:../sa41-60:../sa01-20:../qt01:../qt81-100:${PYTHONPATH:-}"
python -m unittest test_qt120
python audit120.py
