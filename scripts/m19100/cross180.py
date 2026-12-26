"""Cross-check all indicator/weight decisions with Claude ref180 on PYTHONPATH."""
from pathlib import Path
import sys
import ref180
from study180 import run,targets


def check(features):
    for day,info in features.items():
        expected=ref180.alloc(info['returns'],info['ratios'])
        if (info['b'],info['v'],*targets('dynamic',info)[:2])!=expected:
            raise ValueError(day)
    print(len(features),'daily allocations matched')


if __name__=='__main__':
    run(Path(sys.argv[1]),check)
