"""Cross-check archived PnL and concurrency, independently of the simulator."""
from collections import defaultdict
from datetime import datetime,timedelta
from pathlib import Path
import csv,math

def check():
    rows=list(csv.DictReader(''.join(p.read_text() for p in sorted(Path('.').glob('trades.part*'))).splitlines()))
    with open('results.csv') as f: summary=list(csv.DictReader(f))
    assert len(summary)==24
    for s in summary:
        if s['block']!='full': continue
        trades=[r for r in rows if all(s[k]==r[k] for k in ('rule','depth_weight','bp'))]
        events=defaultdict(int)
        weeks=defaultdict(float)
        for t in trades:
            start=datetime.fromisoformat(t['day'])
            end=start+timedelta(minutes=int(t['minutes']))
            assert start<end<datetime(2026,12,1)
            events[start]+=1
            events[end]-=1
            weeks[start.isocalendar()[:2]]+=float(t['net'])
            amount=float(t['amount'])
            assert 0<amount<=100
            # Infer exit notional from two-sided fees. Reconcile mark PnL and carry.
            out=float(t['fees'])*10000/int(t['bp'])-amount
            expected=amount-out+float(t['funding'])-float(t['fees'])-float(t['penalty'])
            assert math.isclose(expected,float(t['net']),abs_tol=.00001)
        occupied=high=0
        for stamp in sorted(events):
            occupied+=events[stamp]
            assert 0<=occupied<=3
            high=max(high,occupied)
        assert not occupied and high==int(s['max_open'])
        assert len(trades)==int(s['n'])
        assert abs(sum(weeks.values())-float(s['net']))<.00001
        assert abs(sum(weeks.values())-sum(sorted(weeks.values(),reverse=True)[:5])-float(s['ex5']))<.00001
    print(len(rows),'checked trade records across eight full runs')

if __name__=='__main__': check()
