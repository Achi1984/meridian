"""Archived account reconciliation. Optionally compare Claude's reference with every daily batch."""
import sys
import csv
from collections import defaultdict, Counter
from pathlib import Path
from study import selector,read_features,load
from datetime import date,timedelta

def reconcile():
    with open('entries.csv') as f: entries=list(csv.DictReader(f))
    with open('weeks.csv') as f: weeks=list(csv.DictReader(f))
    with open('accounts.csv') as f: accounts=list(csv.DictReader(f))
    assert len(weeks)==262 and len(accounts)==24
    for a in accounts:
        if a['block']!='full' or a['bp']!='10': continue
        mode=a['mode']
        w=Counter()
        trades=[t for t in entries if t['mode']==mode]
        assert len(trades)==int(a['n'])==len({t['coin'] for t in trades})
        assert sum(float(t['net']) < -float(t['planned'])-1e-8 for t in trades)==int(a['over_plan'])
        for t in trades:
            d=date.fromisoformat(t['day'])
            w[str(d-timedelta(days=d.weekday()))]+=float(t['net'])
        assert all(abs(w[t['monday']]-float(t[mode]))<1e-6 for t in weeks)
        assert abs(sum(w.values())-float(a['net']))<1e-6
        assert abs(sum(w.values())-sum(sorted(w.values())[-5:])-float(a['ex5']))<1e-6
    print(len(entries),'archived entries checked')

def compare(root,reference):
    sys.path.insert(0,str(reference))
    from selection import select
    batches=defaultdict(list)
    for s in load(root)[0]: batches[s.day].append(s)
    features=read_features(root)
    for rank in [True,False]:
        for guard in [True,False]:
            for day,batch in batches.items():
                rows=[dict(coin=s.coin,depth=s.depth,oi=features[s.coin,day][0],
                           fundingBP=features[s.coin,day][1]) for s in batch]
                actual=selector(features,rank,guard)(batch,Counter())
                assert select(rows,rank,guard)==[s.coin for s in actual]
    print(len(batches),'daily batches x 4 checked')

if __name__=='__main__':
    reconcile()
    if len(sys.argv)>1: compare(Path(sys.argv[1]),Path(sys.argv[2]))
