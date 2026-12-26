"""Cross-check historical feature decisions against Claude ref150.py."""
import sys
from pathlib import Path
from study150 import inputs, paths, observations
import ref150


def check(root):
    longs,_,_=inputs(root)
    _,detail=paths(root,longs)
    first,data,flags=observations(root,longs,detail)
    if not first or not data:
        raise ValueError('empty audit')
    for ts,x in data.items():
        if ref150.flags(*x)!=flags[ts]:
            raise ValueError(ts)
    print(len(data),'timestamps,',len(first),'first events')


if __name__=='__main__':
    check(Path(sys.argv[1]))
