#!/bin/sh
set -eu
export PYTHONPATH="../btc11-20:../btc02-10:../btc-lead:${PYTHONPATH:-}"
python archive30.py
python -m unittest test_transfer30
python transfer30.py
