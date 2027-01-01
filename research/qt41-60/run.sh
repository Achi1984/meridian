#!/bin/sh
set -eu
export PYTHONPATH="../sa01-20:../sa21-40:../sa41-60:../qt21-40:${PYTHONPATH:-}"
if [ "${1:-}" = "--from-clone" ]; then
    git show 15feb1c02efd4a42205fb32ac414a1ac84a55bb7:research/paper-inventory-2026-12-30/variants.csv > variants.csv
    git show f1e02e801340c113d330b525c3eb581756e872be:research/strategy-audit-3439/inventory.csv > inventory.csv
    git show 4dd2d4d6ff9054db0f3be5935761d485cd869bf5:research/ts51/data/exits.csv > exits.csv
    git show ebcc356fabcc8023e0045d1e49bb78a7d7af654f:research/ts61/legs.csv > legs.csv
    mt() { git show "$1:meridian-forward-mt.json" > "$2"; }
    mt 4798d720eaed722229047f54bf5fd6b6d49e37e0 old.json
    mt a9c0e71f8c696db7358b422ec8809a9393625434 middle.json
    mt 98324cd51100efdfd36958ce870938c0ffd7e8e3 now.json
    mt 7eb41542318a184308944984d7a1d13547c7907d mtlatest.json
fi
python -m unittest test_qt60
python kelly.py
python research.py
