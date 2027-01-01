#!/bin/sh
set -eu
export PYTHONPATH="../btc11-20:../btc02-10:../btc-lead:../qt161-180:${PYTHONPATH:-}"
python replaydata.py
python replay.py
python quotes.py
python risk195.py
python -m unittest test_detector test_quotes test_risk
