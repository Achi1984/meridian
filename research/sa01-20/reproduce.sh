#!/bin/sh
set -eu
sha256sum -c sa_inputs.sha256
python -m unittest test_sa_algo test_sa_mt test_sa_re
python sa_algo.py > algo_result.json
python sa_mt.py > mt_result.json
python sa_re.py
python verify_sa.py
