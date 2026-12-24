"""Exploratory attribution for the primary test. Never used to generate signals."""
import csv
from math import fsum
from profile65 import parse,write


def bridge(groups,results):
    for basket,rows in groups.items():
        ref=next(x for x in results if x['basket']==basket and x['rule']=='both' and x['bp']=='7')
        base=next(x for x in results if x['basket']==basket and x['rule']=='pause' and x['bp']=='7')
        if abs(fsum(x['net'] for x in rows)-float(base['net']))>.006:
            raise ValueError('baseline')
        def excluded(x):
            return x['coin_return']<=max(x['btc'],x['eth'])
        blocked=[x for x in rows if excluded(x)]
        large=[x for x in rows if x['per1000']>=30]
        pnl=fsum(x['net'] for x in blocked)
        yield dict(basket=basket,base=len(rows),failed=len(blocked),
                   failed_net=round(pnl,2),large=len(large),
                   failed_large=sum(excluded(x) for x in large),
                   failed_losses=sum(x['net']<0 for x in blocked),
                   other_delta=round(float(ref['delta'])+pnl,2))


if __name__=='__main__':
    with open('entries.csv') as f,open('results.csv') as g:
        write('retention.csv',list(bridge(parse(csv.DictReader(f)),list(csv.DictReader(g)))))
