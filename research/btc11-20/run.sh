#!/bin/sh
set -eu
export PYTHONPATH="../btc02-10:../btc-lead:${PYTHONPATH:-}"
python archives.py
python -m unittest test_follow
python follow.py
python fragility.py
