#!/bin/sh
set -eu
export PYTHONPATH="../qt61-80:../qt41-60:../sa41-60:../sa01-20:../qt01:../qt81-100:../qt101-120:../qt121-140:${PYTHONPATH:-}"
if [ "${1:-}" = "--from-clone" ]; then
    git show ebcc356fabcc8023e0045d1e49bb78a7d7af654f:research/ts61/daily.csv.gz > daily.csv.gz
fi
python -m unittest test_risk160
python risk160.py
