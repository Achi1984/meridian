"""Optional cross-check of all historical paths using separately supplied references."""
from collections import defaultdict
import numpy as np
from episode_ref import episode as claude
from tails_ref import tails as copilot
from returns40 import cases, START, full, COST, episode, tails


def verify():
    groups=defaultdict(dict)
    for (era,cost,lag,name),events in cases():
        active=next(i for i,e in enumerate(events) if e['signal_date'])
        e=events[active:]
        for kind,x in [('QT01',np.array([START]+[r['equity'] for r in e])),
                       ('full',full([r['close'] for r in e],COST[cost])[0])]:
            expected=claude(x.tolist())
            actual=episode(x)
            if actual[1:]!=expected[1:] or abs(actual[0]-expected[0])>1e-12:
                raise ValueError((name,kind,actual,expected))
            groups[era,cost,lag,kind][name]=(x[2:]/x[1:-1]-1).tolist()
    if len(groups)!=16:
        raise ValueError('missing scenarios')
    for g in groups.values():
        a,b=g['RE134'],g['RE81']
        np.testing.assert_allclose(tails(a,b),copilot(a,b),rtol=0,atol=1e-12)
    print('32 episodes and 16 tail comparisons agree')


if __name__=='__main__':
    verify()
