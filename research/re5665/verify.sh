#!/bin/sh
set -eu
cd "$(dirname "$0")"
python fetch.py
python indices.py
python sessions_audit.py
python momentum.py
python earn.py
python rotation.py
python rank.py
python -m unittest -q test_main test_ref57 test_session_gaps earn_test rot_test
