"""Descriptive decomposition only. No reallocation or fitting."""
from pathlib import Path
import csv
from collections import Counter
from datetime import date

def report():
    records=csv.DictReader(''.join(f.read_text() for f in sorted(Path('.').glob('trades.part*'))).splitlines())
    trades=[r for r in records if (r['rule'],r['depth_weight'],r['bp'])==('vol','False','10')]
    assert len(trades)==384
    weeks=Counter()
    excess=[]
    for row in trades:
        net,planned,carry=map(float,(row['net'],row['planned'],row['funding']))
        weeks[date.fromisoformat(row['day']).isocalendar()[:2]]+=net
        if net+planned < -1e-7:
            excess.append((row['coin'],-net-planned,carry))
    print("Selected at 100 nominal",sum(100*float(r['net'])/float(r['amount']) for r in trades))
    print("Actual",sum(weeks.values()),"Top five",weeks.most_common(5))
    print("Overruns",len(excess),"Total",sum(x for _,x,_ in excess))
    print("Within budget before funding",sum(x+y<=1e-7 for _,x,y in excess))
    print("Worst five by overrun",sorted(excess,key=lambda r:-r[1])[:5])

if __name__=='__main__': report()
