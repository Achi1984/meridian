"""SA26–30. Capacity is separate from historical signal evidence."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
from decimal import Decimal as D
from sa_algo import first,validate,report as previous

def capacity(rows):
    results=[]
    bad=Counter()
    for t,count,request,source,asof,received,asks,bids in rows:
        book=dict(request=request,asof=asof,received=received,asks=asks,bids=bids)
        try:
            a,b=validate(book)
            n=int(D(1000)/(10*a[0][0]))
            buy=first([book],request,'asks',n)
            sell=first([book],request,'bids',n)
            results.append((float((buy-sell)/buy*10000),received-request))
        except ValueError as ex:
            bad[str(ex)]+=1
    return dict(observed=len(rows),full=len(results),excluded=dict(bad),
                median_bp=median(x for x,_ in results) if results else None,
                median_rtt_ms=median(x for _,x in results) if results else None)

def report():
    rows=list(map(json.loads,Path('minutes26.jsonl').read_text().splitlines()))
    if len(set(r[0] for r in rows))!=len(rows) or rows!=sorted(rows):
        raise ValueError('duplicate or unordered minutes')
    cov=json.loads(Path('coverage26.json').read_text())
    evidence=previous()
    if cov['actual_fills'] is not None or cov['verified_return'] is not None:
        raise ValueError('review new executions')
    import csv
    with open('legs.csv') as f:
        legs=[int(r['receipt_or_log']) for r in csv.DictReader(f) if r['strategy']=='ALGO-120']
    if min(x[2] for x in rows)<=max(legs)+60000:
        raise ValueError('review time alignment')
    data=dict(closed=evidence['closed'],model_net=evidence['model_net'],
              median_delay_min=evidence['entry_delay_median_min'],verified_pairs=0,
              execution_net=None,last_log=max(legs),first_book=rows[0][2],last_book=rows[-1][2],
              total=sum(r[1] for r in rows),duplicates=sum(r[1]-1 for r in rows),
              expected=(rows[-1][0]-rows[0][0])//60000+1,capacity=capacity(rows),
              separate_forward_coverage=cov['coverage']['forward'])
    return data

if __name__=='__main__':
    print(json.dumps(report(),indent=2))
