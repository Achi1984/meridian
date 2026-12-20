"""One archive pass per UTC day for all time offsets."""
import json
import sys
from probe import candidates
from l2_archive import check_day

DELAYS=(100,250,500,1000,2000,5000)

def collect(t,items):
    return check_day(t,[dict(x,delay_ms=d) for x in items for d in DELAYS])

if __name__=='__main__':
    with open(sys.argv[1]) as f:
        bars=json.load(f)['bars'][:42*96]
        days=candidates(bars)
        volumes={b['time']:b['volume'] for b in bars}
        for items in days.values():
            for item in items:
                item['volume']=volumes[item['at']]
    assert sum(map(len,days.values()))==23
    for t in sorted(days)[int(sys.argv[2])::4]:
        day=collect(t,days[t])
        for r in day['results']:
            print('BOOK '+json.dumps(r,separators=(',',':')),flush=True)
        if day['status']!='ok':
            print('FAILURE',day['diagnostics'])
