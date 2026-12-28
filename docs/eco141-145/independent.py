"""ECO143-144: static exit-day attribution, Vienna. Decimal from JSON. No broker."""
from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path
from zoneinfo import ZoneInfo
import json

root = Path(__file__).resolve().parents[1]
def stamp(ms):
    return datetime.fromtimestamp(ms/1000,ZoneInfo('Europe/Vienna')).isoformat()
def require(ok, label):
    if not ok:
        raise ValueError(label)
def read(file):
    return json.loads(file.read_text(),parse_float=D)
def equal(a,b):
    require(abs(a-b)<D('1e-8'),(a,b))

def audit():
    accounts=sorted(root.glob('raw135/acct/v12-*.json'))
    require(len(accounts)==21,'coverage')
    daily=defaultdict(lambda:dict(exits=0,net=D(0),loss_only=D(0),fees=D(0),funding=D(0)))
    changes=defaultdict(lambda:defaultdict(dict))
    seen=set()
    def interval(ticker,p,end):
        k=(name,ticker,p['at'])
        require(state['start']<=p['at']<end<=state['observed_until'] and k not in seen,k)
        seen.add(k)
        qty=p['qty'] if 'qty' in p else p['amount']/p['entry']
        nominal=qty*p['entry']
        if 'amount' in p:
            equal(nominal,p['amount'])
        require(nominal>0,'nominal')
        changes[ticker][p['at']][k]=nominal.quantize(D('0.00000001'))
        changes[ticker][end][k]=None
        return qty
    for file in accounts:
        name=file.stem
        state=read(file)
        require(state['live'] is False and 1767225600000<=state['start']<state['observed_until']<1798758000000,name)
        symbol=state.get('market','').split('-')[0]
        paths=[root/base/name for base in ('raw80','raw130','raw135/new')]
        if name=='v12-maker108':
            paths.append(root/'raw85/events')
        count=0
        total=D(0)
        for folder in paths:
            for journal in sorted(folder.glob('*.json')):
                for row in read(journal):
                    if row['action']!='exit':
                        continue
                    p=row.get('position',row)
                    end=row.get('exit_time',row['at'])
                    coin=row.get('coin',symbol)
                    require(coin,journal)
                    qty=interval(coin,p,end)
                    price=row['price'] if 'price' in row else p['mark']
                    fees=row['cost'] if 'cost' in row else p['entry_fee']+row['exit_fee']
                    require(fees>=0,'fee')
                    net=qty*(price-p['entry'])-fees-p['funding']
                    equal(net,row['net'])
                    count+=1
                    total+=row['net']
                    bucket=daily[stamp(end)[:10]]
                    bucket['exits']+=1
                    bucket['net']+=row['net']
                    bucket['loss_only']+=min(row['net'],0)
                    bucket['fees']+=fees
                    bucket['funding']+=p['funding']
        require(count==state['closed'],name)
        equal(total,state.get('realized',state['net']))
        if state.get('position'):
            interval(symbol,state['position'],state['observed_until'])
        for coin,p in state.get('positions',{}).items():
            interval(coin,p,state['observed_until'])
    peaks={}
    for coin,times in sorted(changes.items()):
        held={}
        for t,updates in sorted(times.items()):
            for k,v in updates.items():
                if v is None:
                    del held[k]
                else:
                    held[k]=v
            nominal=sum(held.values())
            if nominal>peaks.get(coin,{}).get('nominal',0):
                peaks[coin]=dict(nominal=nominal,time=stamp(t),accounts=sorted(k[0] for k in held))
        require(not held,coin)
    return dict(days=dict(sorted(daily.items())),worst_net=min(daily,key=lambda d:daily[d]['net']),
                worst_loss_only=min(daily,key=lambda d:daily[d]['loss_only']),
                highest_fees=max(daily,key=lambda d:daily[d]['fees']),peaks=peaks)
if __name__=='__main__':
    print(json.dumps(audit(),default=str,indent=2))
