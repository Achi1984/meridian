#!/bin/sh
set -eu
export PYTHONPATH="../btc21-30:../btc11-20:../btc02-10:../btc-lead:${PYTHONPATH:-}"
python archive40.py
python -m unittest test_phase40
python phase40.py
