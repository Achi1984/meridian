"""Optional arithmetic checks with external reference files."""
import prepare360 as prep
import study360 as m
import candle_ref,vol_ref
from math import isclose

count=0
raw=prep.size


def checked(closes):
    global count
    v=raw(closes)
    assert isclose(v,vol_ref.size(closes),abs_tol=1e-10)
    count+=1
    return v


if __name__=='__main__':
    panels=m.panels()
    for g in panels:
        for t in g:
            assert candle_ref.flags(*t['candle'])==m.flags(*t['candle'])
    prep.size=checked
    prep.main()
    print(sum(map(len,panels)),count)
