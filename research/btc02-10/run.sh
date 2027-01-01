#!/bin/sh
set -eu
export PYTHONPATH="../btc-lead:${PYTHONPATH:-}"
python fetch.py
python -m unittest test_intraday
python intraday.py
