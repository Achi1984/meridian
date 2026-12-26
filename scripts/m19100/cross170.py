"""Reconcile each ledger to Claude ref170. Requires ref170 on PYTHONPATH."""
from pathlib import Path
import sys
import math
from ref170 import metrics
from study170 import run


def check(trades,s):
    for a,b in zip(metrics(trades),(s['total'],s['own'],s['dd_pct'])):
        if a is None and b is None:
            continue
        if a is None or b is None or not math.isclose(a,b,abs_tol=1e-8,rel_tol=0):
            raise ValueError('ledger discrepancy')


if __name__=='__main__':
    run(Path(sys.argv[1]),check)
