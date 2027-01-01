#!/bin/sh
set -eu
export PYTHONPATH="../sa41-60:${PYTHONPATH:-}"
if [ "${1:-}" = "--from-clone" ]; then
    git show 15feb1c02efd4a42205fb32ac414a1ac84a55bb7:research/paper-inventory-2026-12-30/variants.csv > variants.csv
    git show f1e02e801340c113d330b525c3eb581756e872be:research/strategy-audit-3439/inventory.csv > inventory.csv
    git show 6c45539e8a94bc155e9ed89098cfbfabd90e2587:fib-demo.json > fib.json
    git show c5b7197a0b9e9c591034309797439361d8ad9da9:state.json > algo.json
fi
python -m unittest test_rank test_capital test_history
python rank.py
python capital.py
python history.py
