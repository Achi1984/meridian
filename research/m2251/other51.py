"""Private offline paper reconciliation. No networking or account writes."""
from collections import Counter
import json
import math
from pathlib import Path
from statistics import median
import sys

LOCK=1798758000000
HOLD=32*900000


def require(ok):
    if not ok:
        raise ValueError('paper record or coverage')


def equal(a,b):
    require(math.isfinite(a) and math.isfinite(b) and abs(a-b)<1e-7)


def stamp(t):
    require(type(t) is int and 0<t<LOCK)
    return t


def calc(p,price,credit,rate=.0008):
    side,x,q=p['side'],p['entry'],p['qty']
    require(side in (-1,1) and min(price,x,q)>0)
    gross=side*q*(price-x)
    fee=rate*q*(x+price)
    equal(p['gross'],gross)
    equal(p['cost'],fee)
    equal(p['net'],gross-fee+credit)
    return gross,fee,credit


def summary(rows,closed,equity,initial):
    gross,fee,credit=(math.fsum(r[i] for r in rows) for i in range(3))
    net=gross-fee+credit
    equal(initial+net,equity)
    return dict(closed=closed,opened=len(rows)-closed,gross=gross,fee=fee,
                funding_credit=credit,net=net,stress=net-fee)


def mr(s):
    require(s['paper'] is True and not s['closed'] and s['bot'] in ('MR07','MR08','MR09','MR10'))
    stamp(s['last']*1000)
    rows=[]
    for symbol,p in s['positions'].items():
        require(p['symbol']==symbol and stamp(p['at']*1000)<=stamp(p['updated']*1000))
        rows.append(calc(p,p['mark'],p['funding']))
    return summary(rows,0,s['equity'],s['initial'])


def volume(s,kind):
    d=s[kind]
    t=s['totals'][kind]
    require(d['version']=='V12.176' and stamp(s['cutoff'])<=stamp(s['updated']))
    opened=[m['position'] for m in d['markets'].values() if m['position']]
    require(len(opened)==t['open'] and len(d['journal'])==t['closed'])
    rows,ages,wait=[],[],[]
    seen=set()
    for p in d['journal']+opened:
        key=p['coin'],stamp(p['signal'])
        require(key not in seen and p['source']==kind)
        seen.add(key)
        b=p['book']
        require(b['status']=='ok' and b['observed']==p['at'] and
                0<b['bid']<=b['ask'] and stamp(b['book_ts'])<=stamp(p['at']) and
                p['signal']<=p['at']<=stamp(p['marked'])<=s['updated'])
        equal(p['entry'],b['ask'] if p['side']==1 else b['bid'])
        ages.append(p['at']-b['book_ts'])
        wait.append((p['at']-p['signal'])/1000)
        rows.append(calc(p,p['price'],p['funding']))
    r=summary(rows,t['closed'],t['equity'],d['initial'])
    for k,j in [('fee','costs'),('net','net'),('stress','stress'),('funding_credit','funding')]:
        equal(r[k],t[j])
    equal(sum(p['net'] for p in d['journal']),t['realized'])
    return dict(r,signal_age_sec=median(wait),book_age_ms=median(ages),max_age_ms=max(ages))


def orders(s,events):
    posted,settled={},{}
    ages,delays=[],[]
    for e in events:
        if e['action']=='post':
            order={k:v for k,v in e.items() if k!='action'}
            dest=posted
        elif e['action'] in ('expired','fill'):
            order=e['order']
            dest=settled
        else:
            continue
        key=(e['coin'],stamp(order['signal']))
        require(key not in dest and e['coin']==order['coin'])
        require(key[1]<=stamp(order['at']) and stamp(order['exchange_ms'])<=order['at'])
        dest[key]=order
        if e['action']=='fill':
            require(order['at']<=e['at'] and e['qty']<=order['lots']*order['lot']+1e-8)
            equal(e['amount'],order['limit']*e['qty'])
            delays.append((e['at']-order['at'])/1000)
            ages.append(order['at']-order['exchange_ms'])
    require(len(settled)==s['orders'] and settled==posted)
    return dict(order_count=len(settled),missing_post=len(settled)-len(posted),
                median_first_fill_sec=median(delays),median_book_ms=median(ages))


def basket(s,events):
    require(s['mode'] in ('fixed','corr','maker') and s['live'] is False
            and s['role']=='paper' and not s['positions'] and s['minutes']==480)
    maker=s['mode']=='maker'
    begin,end=stamp(s['start']),stamp(s['observed_until'])
    rows=[]
    exits,entries={},{}
    paid={}
    actions=Counter()
    for e in events:
        a=e['action']
        actions[a]+=1
        if a not in ('entry','fill','exit','funding'):
            continue
        coin=e['coin']
        require(begin<=stamp(e['at'])<=end)
        if a=='funding':
            k=(coin,e['at'])
            require(maker and k not in paid)
            paid[k]=e
            continue
        key=(coin,e['position']['at'] if maker and a=='exit' else e['at'])
        dest=exits if a=='exit' else entries
        require(key not in dest and (a=='exit' or a==('fill' if maker else 'entry')))
        dest[key]=e
    require(entries.keys()==exits.keys() and len(exits)==s['closed'])
    report=orders(s,events) if maker else {}
    if maker:
        require(actions['fill']==s['fills'] and actions['fill']+actions['expired']==s['orders']
                and actions['expired']==s['expired'] and not s['pending'])
        require(sum(p['partial'] for p in entries.values())==s['partials'])
    for key,p in entries.items():
        coin,at=key
        x=exits[key]
        q,amount=p['qty'],p['amount']
        require(q>0 and amount>0)
        if maker:
            pos=x['position']
            close=x['at']
            require(close==pos['signal']+HOLD and pos['signal']==p['order']['signal'])
            equal(pos['entry'],p['order']['limit'])
            equal(pos['qty'],q)
            equal(pos['amount'],amount)
            equal(q*pos['entry'],amount)
            price=pos['mark']
            fee=amount*.0002
            equal(p['fee'],fee)
            funding=0.
            for k in list(paid):
                if k[0]==coin and at<k[1]<=close:
                    f=paid.pop(k)
                    charge=q*f['price']*f['rate']
                    equal(f['paid'],charge)
                    funding+=charge
            equal(pos['funding'],funding)
        else:
            require(at+HOLD==stamp(x['exit_time'])<=end)
            equal(p['entry'],x['entry'])
            equal(q*p['entry'],amount)
            equal(amount,x['amount'])
            price=x['price']
            fee=amount*.0007
            equal(p['entry_fee'],fee)
            funding=x['funding']
        require(price>0)
        fee+=q*price*.0007
        gross=q*price-amount
        equal(x['cost'],fee)
        equal(x['net'],gross-fee-funding)
        equal(x['stress'],x['net']-fee)
        rows.append((gross,fee,-funding))
    require(not paid)
    r=summary(rows,len(rows),s['equity'],s['initial'])
    equal(r['fee'],s['cost'])
    equal(r['net'],s['net'])
    equal(r['funding_credit'],-s['funding'])
    equal(r['stress']+s['initial'],s['equity_stress'])
    equal(s['cash'],s['equity'])
    return dict(r,**report)


def run(root,v):
    results={}
    for name in ['mr-paper-mr%02d'%i for i in range(7,11)]+['v12-maker108','v12-corr-5000','v12-portfolio-5000']:
        path=root/name
        s=json.loads((path/'state.json').read_text())
        if name.startswith('mr'):
            require(s['bot']==name[-4:].upper())
            results[name]=mr(s)
        else:
            events=[e for f in (path/'events').glob('*.json') for e in json.loads(f.read_text())]
            results[name]=basket(s,events)
    for k in ('volume','cascade'):
        results[k]=volume(v,k)
    return results


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]),json.load(sys.stdin)),indent=2))
