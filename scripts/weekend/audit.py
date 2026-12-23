"""Descriptive timing and coverage checks only, no trading decisions."""
import csv
from statistics import median
from panels import load, HOURLY, SOURCE, sunday, bp, save


def main():
    source=load('source.json',SOURCE)
    hour=load('opening.json',HOURLY)
    cuts={d:(u,v) for d,u,v in source['windows']}
    with open('diagnostics.csv') as f:
        rows=list(csv.DictReader(f))
    output=[]
    for r in rows:
        if r['panel']!='A' or r['signal']!='True':
            continue
        market=r['market']
        prior,opened,entry,_=sunday(hour[market+'60'],*cuts[r['day']])
        diff=float(r['expected'])-bp(prior,entry)
        output.append(dict(day=r['day'],market=market,coin=r['coin'],expected=r['expected'],
                           move18=r['gap'],move19=round(bp(prior,entry),6),
                           rest18=r['rest'],rest19=round(diff,6),
                           same_sign=diff*float(r['rest'])>0))
    save('timing.csv',output)
    with open('alignment.csv') as f:
        comparisons=list(csv.DictReader(f))
    for market in ('NQ','ES'):
        matches=[abs(float(r['gap_diff_bp'])) for r in comparisons if r['market']==market]
        print(market,len(matches),'median abs gap difference bp',median(matches),
              'at least 10 bp',sum(x>=10 for x in matches))


if __name__=='__main__':
    main()
