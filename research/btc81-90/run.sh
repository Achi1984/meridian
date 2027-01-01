#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="../btc71-80:../btc02-10:../btc-lead:."
python -m unittest test_study90
python study90.py
python validate90.py
