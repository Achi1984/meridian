"""Frozen diagnostics. No order times inferred from log events."""
import json,sys,statistics
from decimal import Decimal as D
import timing40,algo480,funding39
from timing40 import ROOT
from verify35 import read,check
import analysis35

def net(legs,paid):
    check(len(legs)==2 and legs[0]['leg']=='entry' and legs[1]['leg']=='exit')
    cash=fees=impact=D(0)
    for r in legs:
        fee=r['value']*(7 if r.get('symbol','ALGO')=='ALGO' else 8)/10000
        check(abs(fee-r['fee'])<D('1e-10'))
        direction=r.get('direction',1 if r['leg']=='entry' else -1)
        cash-=direction*r['value']
        fees+=fee
        impact+=r['impact']
    return cash-fees-paid,cash-2*fees-paid-max(0,paid)-impact

def run():
    times=timing40.run()
    fund=funding39.run()
    old=analysis35.calculate()
    long=algo480.run()
    check(all(r['matched'] for x in fund.values() for r in x['rows']))
    current=times['wld'][5]
    check(current['signal']<current['stop']<current['received'] and current['stop_print'][0]==710939008)
    ref=current['stop']
    proof=json.loads(read(ROOT/'touch40/wld.json','1dba775ee76936109f29f508a865c60c85e163465ceac7b5fc51903d2b085e4a'),parse_float=D)
    seg=proof['archive']['segments'][str(ref)]
    levels,top,next_ms=analysis35.reconstruct(dict(seg,file=str(ROOT/'touch40'/seg['file'])),'WLD-USDT-SWAP',ref)
    check(top==proof['top']['WLD-USDT-SWAP/'+str(ref)] and not proof['ties'])
    details={}
    for book,data in fund.items():
        name='WLD' if book=='WLD' else 'ALGO'
        other=book=='ALGO480'
        legs=long['legs'] if other else [r for r in old['legs'] if r['symbol']==name]
        items=[]
        for r in data['rows']:
            n=r['n']
            pair=[x for x in legs if x['n']==n]
            check(len(pair)==2)
            proxy=stress=None
            if all(x['value'] is not None for x in pair):
                proxy,stress=net(pair,r['mark_reference_lots'])
            items.append(dict(n=n,proxy=proxy,stress=stress,actual=None))
        good=[x for x in items if x['proxy']!=None]
        details[book]=dict(count=len(good),proxy=sum(x['proxy'] for x in good),
            stress=sum(x['stress'] for x in good),rows=items,funding=data['totals'],state='BLOCKED')
    return dict(times=times,books=details,touch=top,state='LOCKED')
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
