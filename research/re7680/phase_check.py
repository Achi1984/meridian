"""Chronological scalar replay, independent of the pandas signal implementation."""
from math import fsum
from experiment import load, inputs, ASSETS


def targets(x,lag):
    active = False
    result = [0]*lag
    for i,p in enumerate(x[:-lag]):
        if i>=20 and p>max(x[i-20:i]):
            active = True
        elif i>=10 and p<min(x[i-10:i]):
            active = False
        result.append(int(active and i>=199 and p>fsum(x[i-199:i+1])/200))
    return result


def verify(fn):
    c,o,r = load()
    count = 0
    for s in ASSETS:
        for lag in (1,2):
            expected = inputs(c[s],o[s],r,lag).phase.fillna(0).tolist()
            if list(fn(c[s].tolist(),lag))!=expected:
                raise ValueError((s,lag))
            count += len(expected)
    print(count)


if __name__=='__main__':
    verify(targets)
