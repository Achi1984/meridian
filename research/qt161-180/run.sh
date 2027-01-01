#!/bin/sh
set -eu
export PYTHONPATH="../btc-lead:${PYTHONPATH:-}"
python -m unittest test_speed test_depth
python speed.py
python depth.py
