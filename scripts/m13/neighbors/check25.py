"""Reconcile archived journals without the minute archives."""
from collections import Counter
import csv
from datetime import date,timedelta
from pathlib import Path

def read(name):
    with open(name+'.csv') as f: return list(csv.DictReader(f))

def check():
    runs=read('trials')
    assert len(runs)==42
    count=0
    for r in runs:
        if r['block']!='full' or r['bp']!='10': continue
        trades=read('ledger_'+r['name'])
        count+=len(trades)
        assert len(trades)==int(r['n'])
        events=Counter()
        weeks=Counter()
        for t in trades:
            day=date.fromisoformat(t['day'])
            start=day.toordinal()*1440
            end=start+int(t['minutes'])
            assert start<end<date(2026,12,1).toordinal()*1440
            weeks[day-timedelta(days=day.weekday())]+=float(t['net'])
            events[start]+=1
            events[end]-=1
            if t['restored']: assert int(t['restored'])==int(t['reduced'])+60
            if r['name']=='withOI' and t['reduced']: assert float(t['oi_pct'])<0
            if t['reduced'] and t['partial']: assert t['restored']
        assert abs(sum(weeks.values())-float(r['net']))<1e-5
        assert abs(sum(weeks.values())-sum(max(0,v) for _,v in weeks.most_common(5))-float(r['ex5']))<1e-5
        n=high=0
        for key in sorted(events):
            n+=events[key]
            high=max(high,n)
            assert 0<=n<=3
        assert n==0 and high==int(r['max_open'])
    print(count,'journal rows across seven full simulations')

if __name__=='__main__': check()
