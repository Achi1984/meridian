#!/bin/sh
set -eu
export PYTHONPATH="../sa01-20:../sa41-60:${PYTHONPATH:-}"
if [ "${1:-}" = "--verify-clone" ]; then
    git show c046998b369e0b828b5e715c3ff1c4ed936f279e:state.json | cmp - algo140.json
    git show bf5ee9b4a843a7306640b07a3438cbe5b5c53261:meridian-forward-mt.json | cmp - mt140.json
    git show ebcc356fabcc8023e0045d1e49bb78a7d7af654f:research/ts61/legs.csv | awk 'NR==1 || /^ALGO-120,/' | cmp - legs140.csv
fi
python -m unittest test_execution140
python execution140.py
