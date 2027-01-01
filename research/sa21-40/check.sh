#!/bin/sh
set -eu
export PYTHONPATH="../sa01-20:${PYTHONPATH:-}"
sha256sum -c checks26.sha256
python -m unittest test_re21 test_algo26 test_mt31 test_risk36 test_luck39
python re21.py
python algo26.py > algo26.json
python mt31.py > mt31.json
python luck39.py > luck.json
