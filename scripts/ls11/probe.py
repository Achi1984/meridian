"""Reproduce the fixed LS11 sample on the pinned V12 data revision."""
import json
import sys
from attribution import permits
from challengers import falling
from sweep import _signals,BAR,DAY
from maker import _limit
from l2_archive import check_day

def candidates(b):
    mask=falling(b,permits(b,dict(tick=.1,slip_bps=2,fee_bps=5)))
    days={}
    for x,y in zip(b,_signals(b,'LS02')):
        if mask.get(x['time']) and y:
            at=x['time']+BAR
            days.setdefault(at-at%DAY,[]).append(dict(at=at,side=y[0],limit=_limit(x['close'],.1,y[0])))
    return days

if __name__=='__main__':
    with open(sys.argv[1]) as f:
        days=candidates(json.load(f)['bars'][:42*96])
    assert sum(map(len,days.values()))==23
    for t in sorted(days)[int(sys.argv[2])::4]:
        print('EVIDENCE '+json.dumps(check_day(t,days[t]),separators=(',',':')),flush=True)
