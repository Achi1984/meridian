#!/bin/sh
set -eu
cd "$(dirname "$0")/../btc31-40"
export PYTHONPATH="../btc21-30:../btc11-20:../btc02-10:../btc-lead:.:../btc61-70"
python -m unittest test_stress
python ../btc61-70/stress.py
