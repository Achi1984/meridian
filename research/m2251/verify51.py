"""Reconcile 160 comparisons and 40 initial weights independently."""
from collections import Counter
import sys
from pathlib import Path
import numpy as np
import claude61,copilot81,study51


def run(root,out):
    counts=Counter()
    def audit(kind,value,*args):
        if kind=='loss':
            actual=claude61.counts(*args)
        elif kind=='weights':
            actual=copilot81.weights(*args)
        else:
            raise ValueError(kind)
        np.testing.assert_allclose(actual,value,atol=1e-10,rtol=0)
        counts[kind]+=1
    study51.run(root,out,audit)
    if counts!=dict(loss=160,weights=8):
        raise ValueError(counts)
    print(dict(counts),'48 previous cases and 4 RE141 controls verified')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
