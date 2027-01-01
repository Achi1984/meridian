#!/bin/sh
set -eu
if [ "${1:-}" = "--from-clone" ]; then
  for x in prices volumes; do
    git show "0530aeaad859ae3c219e273d9541d68688958142:research/ts151/ts41/$x.csv.gz" > "$x.csv.gz"
  done
fi
python -m unittest test_lead
python lead.py
