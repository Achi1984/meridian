"""Reconcile paper exits and independent, asynchronous TS81 observations."""
import csv
from datetime import datetime, timezone
from decimal import Decimal as D
from hashlib import sha256
import json
from math import fsum, isclose
from pathlib import Path
from statistics import median


def utc(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()


def inputs():
    raw=Path('evidence_inputs.json').read_bytes()
    legs=Path('../qt121-140/legs140.csv').read_bytes()
    if (sha256(raw).hexdigest()!='b69cfe896bf853adea28dd3b03ee76846f5535ae3e8cc9265aa877b8f0a3cdca'
        or sha256(legs).hexdigest()!='d223445886657a35855825fa3a5053c381742c1d5ad4c2f5a6c4ca4a28043915'):
        raise ValueError('revised evidence')
    return json.loads(raw),list(csv.DictReader(legs.decode().splitlines()))


def probe(obs,last):
    a=obs['algo']
    r=a['raw']
    b=r['book']
    if (not a['usable'] or r['instrument']!='ALGO-USDT-SWAP' or r['signal'] is not None
        or not last<obs['slot']<=r['request']<=int(b['ts'])<=r['received']<obs['slot']+60000):
        raise ValueError('reassess sample time or signal')
    mult=D(r['spec']['ctVal'])*D(r['spec']['ctMult'])
    top=D(b['asks'][0][0])
    bid=D(b['bids'][0][0])
    if not top>bid>0 or mult!=10:
        raise ValueError('book or contract')
    count=D(1000)//(top*mult)
    cost=D(0)
    remaining=count
    prior=top
    for level,(price,size,*_) in enumerate(b['asks'],1):
        p,q=D(price),D(size)
        if p<prior or q<=0:
            raise ValueError('invalid depth')
        prior=p
        part=min(q,remaining)
        cost+=part*mult*p
        remaining-=part
        if remaining==0:
            break
    buy=next(x for x in a['sides'] if x['side']=='buy')
    if (remaining or not buy['probe_only'] or any(x['fill'] is not None for x in a['sides'])
        or cost!=D(str(buy['value'])) or level!=buy['levels']):
        raise ValueError('reassess liquidity')
    return dict(slot=utc(obs['slot']),book=utc(int(b['ts'])),received=utc(r['received']),
                spread_bp=float(20000*(top-bid)/(top+bid)),contracts=int(count),levels=level,
                buy_usdt_before_fees=float(cost),within_1000_before_fees=cost<=1000)


def audit(obj,legs):
    s=obj['state']
    events=[e for group in obj['events'].values() for e in group]
    if (s['mode']!='paper' or s['live'] is not False or s['market']!='ALGO-USDT-SWAP'
        or s['minutes']!=120 or s['version']!='V12.61' or s['position'] is not None
        or s['closed']!=len(events) or len(legs)!=2*len(events)
        or len(set(e['at'] for e in events))!=len(events)):
        raise ValueError('new state')
    ledger={(int(x['start']),x['leg']):x for x in legs}
    delays={'entry':[],'exit':[]}
    for e in events:
        gross=e['qty']*(e['price']-e['entry'])
        net=gross-.0007*e['qty']*(e['entry']+e['price'])-e['funding']
        if (e['action']!='exit' or e['exit_time']-e['at']!=7200000 or
            not isclose(net,e['net'],abs_tol=1e-8)):
            raise ValueError('booking')
        for side,t,p in [('entry',e['at'],e['entry']),('exit',e['exit_time'],e['price'])]:
            x=ledger[e['at'],side]
            receipt=int(x['receipt_or_log'])
            if (t!=int(x['model']) or p!=float(x['reference']) or x['quote_price']
                or x['exchange_fill'] or not t<=receipt<=s['observed_until']):
                raise ValueError('timing, price or new evidence')
            delays[side].append((receipt-t)/60000)
    total=fsum(e['net'] for e in events)
    if not isclose(total,s['net'],abs_tol=1e-8) or not isclose(1000+total,s['cash']):
        raise ValueError('cash')
    last=max(int(x['receipt_or_log']) for x in legs)
    return dict(state_until=utc(s['observed_until']),paper_net_usdt=total,exits=len(events),
        last_log=utc(last),log_delay_min_median={k:median(v) for k,v in delays.items()},
        legs=len(legs),verified_quotes=0,verified_fills=0,execution_net=None,execution_kelly=None,
        separate_probes={k:probe(v,last) for k,v in obj['observations'].items()})


if __name__=='__main__':
    Path('evidence150.json').write_text(json.dumps(audit(*inputs()),indent=2,allow_nan=False)+'\n')
