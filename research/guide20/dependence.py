"""Calendar clustering, not an independence test."""
from report import collect,score,mean
from collections import defaultdict

rows,_ = collect(['ledger.txt'])
for lane in ('trend','flush','noOI'):
    days = defaultdict(list)
    trades = [r for r in rows if r['lane']==lane]
    for r in trades:
        days[r['start']//86400].append(score(r))
    print(lane,len(days),'days',sum(sum(v)>0 for v in days.values()),'positive',
          'equal-day mean',mean(map(mean,days.values())),
          'without best entry day',sum(map(score,trades))-max(map(sum,days.values())),
          'ex2024 stress',sum(score(t,16) for t in trades if t['year']!=2024),
          'long',sum(t['side']==1 for t in trades),'wins',sum(score(t)>0 for t in trades))
