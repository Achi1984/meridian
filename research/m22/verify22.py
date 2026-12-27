"""Cross-check each order and each pair of sleeve returns."""
from collections import Counter
import math
from pathlib import Path
import sys
import claude01,copilot31ref,study22


def run(root,out):
    counts=Counter()
    def audit(kind,value,*args):
        if kind=='limit':
            ref=claude01.weight(*map(float,args))
        else:
            ref=copilot31ref.corr(*args)
        if ref is None or not math.isclose(value,ref,abs_tol=1e-10,rel_tol=0):
            raise ValueError((kind,value,ref))
        counts[kind]+=1
    study22.run(root,out,audit)
    if counts!=dict(limit=1048,corr=48):
        raise ValueError(counts)
    print(dict(counts),'48 paths and 32 previous cases reconciled')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
