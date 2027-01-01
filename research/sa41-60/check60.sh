#!/bin/sh
# Fresh checkout, from research/sa41-60
set -eu
export PYTHONPATH="../sa01-20:../sa21-40:${PYTHONPATH:-}"
if [ "${1:-}" = "--from-clone" ]; then
    (cd ../sa01-20 && sh sa_inputs.sh)
    git show 15feb1c02efd4a42205fb32ac414a1ac84a55bb7:research/paper-inventory-2026-12-30/variants.csv > variants.csv
    git show f1e02e801340c113d330b525c3eb581756e872be:research/strategy-audit-3439/inventory.csv > inventory.csv
    git show 7eb41542318a184308944984d7a1d13547c7907d:meridian-forward-mt.json > mtlatest.json
    git show e8090a76824230980d114f1eadc91d91c56d9d2b:state.json > algo51.json
    for f in old.json middle.json now.json algo_state.json exits.csv daily.csv.gz re_result.csv; do
        cp "../sa01-20/$f" "$f"
    done
fi
sha256sum -c inputs60.sha256
python -m unittest test_inv41 test_phase46 test_algo51 test_mt56
python inv41.py
python phase46.py
python algo51.py > result51.json
python mt56.py > mt56.json
