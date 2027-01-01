#!/bin/sh
set -eu
export PYTHONPATH="../qt01:../qt02-20:../sa01-20:../sa21-40:../sa41-60:${PYTHONPATH:-}"
if [ "${1:-}" = "--from-clone" ]; then
    ts=ebcc356fabcc8023e0045d1e49bb78a7d7af654f
    git show "$ts:research/ts61/daily.csv.gz" > daily.csv.gz
    git show "$ts:research/ts61/legs.csv" > legs.csv
    mt() { git show "$1:meridian-forward-mt.json" > "$2"; }
    mt 4798d720eaed722229047f54bf5fd6b6d49e37e0 old.json
    mt a9c0e71f8c696db7358b422ec8809a9393625434 middle.json
    mt 98324cd51100efdfd36958ce870938c0ffd7e8e3 now.json
    mt 7eb41542318a184308944984d7a1d13547c7907d mtlatest.json
fi
python -m unittest test_qt40
python returns40.py
python execution40.py
