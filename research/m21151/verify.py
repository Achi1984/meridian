"""Cross-check trade decisions with independent implementations."""
from collections import Counter
from pathlib import Path
import math
import sys
import joint,claude151,copilot161


def run(root,out):
    counts=Counter()
    def compare(name,got,want):
        if not math.isclose(got,want,abs_tol=1e-10,rel_tol=0):
            raise ValueError((name,got,want))
        counts[name]+=1

    def audit(model,a,b,w,c,s,h,reduced,size):
        if model in ('share','joint','joint_yield'):
            compare('Copilot',reduced,w*copilot161.factor(a.tolist(),b.tolist()))
        if model in ('cap','joint','corr','joint_yield'):
            compare('Claude',size,claude151.weight(float(c),float(s),float(h),float(reduced)))

    joint.run(root,out,audit)
    if counts!=dict(Claude=4192,Copilot=3144):
        raise ValueError(counts)
    print(dict(counts))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
