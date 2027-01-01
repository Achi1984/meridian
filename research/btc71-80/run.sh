#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="../btc02-10:../btc-lead:."
python -m unittest test_breakout
python breakout.py
python audit80.py
