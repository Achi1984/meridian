"""Standard-library check of archived outcomes without network access."""
import csv,math
from collections import defaultdict
from pathlib import Path
from datetime import date,timedelta

def rows(name):
    with open(name) as f:
        return list(csv.DictReader(f))

def verify():
    e=list(csv.DictReader(''.join(Path(f'events.csv.0{i}').read_text() for i in range(8)).splitlines()))
    assert len(e)==2805 and len({(r['coin'],r['day']) for r in e})==len(e)
    assert sum(bool(r['long']) for r in e)==2728
    for r in e:
        assert date.fromisoformat(r['day'])+timedelta(days=5)<date(2026,12,1)
        if r['long']:
            for side,sign in [('long',-1),('short',1)]:
                assert abs(float(r[side])-float(r[side+'Raw'])-sign*float(r['paid']))<2e-6
            assert abs(float(r['long'])+float(r['short'])+2*float(r['cost']))<3e-6
    for r in rows('stress2329.csv'):
        w=defaultdict(float)
        for t in e:
            if t['age']==r['age'] and r['block'] in ('all',t['block']) and t[r['side']]:
                day=date.fromisoformat(t['day'])
                w[day-timedelta(days=day.weekday())]+=float(t[r['side']])-float(t['cost'])
        assert len(w)==int(r['weeks'])
        assert math.isclose(sum(w.values())-sum(sorted([x for x in w.values() if x>0],reverse=True)[:5]),float(r['stress']),abs_tol=1e-5)
    for r in rows('summary2329.csv'):
        w=defaultdict(float)
        for t in rows('trades2329.csv'):
            if t['side']==r['side'] and r['block'] in ('all',t['block']) and t[r['rule']]=='True':
                w[t['day']]+=float(t['net'])
        assert len(w)==int(r['n']) and abs(sum(w.values())-float(r['net']))<.0001
    print('Verified 2,805 events, 30 stress rows and 18 weekly summaries.')

if __name__=='__main__':
    verify()
