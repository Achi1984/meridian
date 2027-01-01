"""Descriptive only. No re-selection of factors."""
import csv
from collections import defaultdict
from statistics import mean
from study import load,write,sign,account


def run():
    days=load()
    with open('features.csv') as f:
        features=defaultdict(list)
        for r in csv.DictReader(f):
            features[r['day']].append(r)
    with open('context.csv') as f:
        ctx={r['day']:r for r in csv.DictReader(f)}
    stats=defaultdict(list)
    for d,block,h,_,_,(marks,paid,exits) in days:
        for i,r in enumerate(features[d],2):
            if r['total']=='':
                continue
            gross=(exits[i]-exits[1]-paid[i,-1]+paid[1,-1])/2
            fee=.001*(1+(exits[i]+exits[1])/2)
            for factor in ('strength','dominance','stable','spot','futures','crowding','direction','supply'):
                if factor=='supply':
                    if not ctx[d]['supply_delta']:
                        continue
                    side=sign(float(ctx[d]['supply_delta']))
                else:
                    side=int(r[factor])
                if side:
                    stats[block,h,factor,side].append(10000*(side*gross-fee))
    write('effects',[dict(block=b,h=h,factor=k,side=s,n=len(v),net_bp=mean(v))
                     for (b,h,k,s),v in sorted(stats.items())])
    checks=[]
    for h in (12,96):
        for block in ('early','late'):
            subset=[]
            for d,b,t,s,a,w in days:
                if (b,t)!=(block,h):
                    continue
                masked=[(dist,old if r['total'] else 0,direction)
                        for (dist,old,direction),r in zip(a,features[d],strict=True)]
                subset.append((d,b,t,s,masked,w))
            full,_=account(subset,'reference',.001)
            double,log=account(subset,'reference',.002)
            omit=[x['day'] for x in sorted(log,key=lambda x:-x['net'])[:5]]
            stress,_=account(subset,'reference',.002,omit)
            checks.append(dict(block=block,h=h,**full,double=double['net'],combined=stress['net']))
    write('matched',checks)
    for block in ('early','late'):
        group=[r for rows in features.values() for r in rows if r['block']==block]
        print(block,len(group),sum(bool(x['total']) for x in group),sum(not x['spot_volume'] for x in group))
        overlap=[r for d,r in ctx.items() if (d<'2024')==(block=='early') and r['stable_delta'] and r['supply_delta']]
        print(len(overlap),sum(sign(float(r['stable_delta']))==sign(float(r['supply_delta'])) for r in overlap))


if __name__=='__main__':
    run()
