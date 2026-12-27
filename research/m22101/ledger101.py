"""Private, read-only M22.101 journal loader. No account data written."""
from hashlib import sha256
import json
from math import fsum, isfinite
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m2251'))
from paper51 import PINS, LOCK, reconcile, near
from other51 import basket, mr, require

DIGEST='acaf9cfccc2bb288e91a5c82b0268422a667c706a1096299fe0fe04dc0097c4f'
BASKETS={'v12-corr-5000':'corr','v12-portfolio-5000':'fixed','v12-maker108':'maker'}


def trade(name,event):
    """Emit one completed long. The key uses signal time, including Maker108."""
    require(event['action']=='exit')
    if name=='v12-maker108':
        p=event['position']
        at,close=p['signal'],event['at']
        require(at<=p['at']<close)
        symbol,price=event['coin'],p['mark']
        fee=event['cost']
    else:
        p=event
        at,close=p['at'],p['exit_time']
        price=p['price']
        if name in BASKETS:
            symbol,fee=p['coin'],p['cost']
        else:
            symbol=name.split('-')[1].upper()
            fee=p['entry_fee']+p['exit_fee']
    require(symbol.isalnum() and symbol.upper()==symbol)
    require(type(at) is int and type(close) is int and 0<at<close<LOCK)
    size=p['entry']*p['qty']
    gross=(price-p['entry'])*p['qty']
    credit=-p['funding']
    require(0<size and 0<=fee and min(p['entry'],p['qty'],price)>0)
    require(all(isfinite(v) for v in (gross,fee,credit,size)))
    near(gross-fee+credit,event['net'])
    return dict(account=name,symbol=symbol,side=1,at=at,exit=close,gross=gross,
                fee=fee,credit=credit,size=size,net=event['net'])


def account(name,state,events):
    if name.startswith('mr-paper-'):
        require(state['bot']==name[-4:].upper())
        mr(state)
        return []
    require(state['live'] is False and 0<state['start']<state['observed_until']<LOCK)
    if name.startswith(('v12-phase-','v12-young-')):
        require(not state['positions'] and not state['closed'] and not events)
        for key in ('net','cost','funding'):
            near(state[key],0.)
        near(state['initial'],state['equity'])
        return []
    if name in BASKETS:
        require(state['mode']==BASKETS[name])
        ref=basket(state,events)
        credit=ref['funding_credit']
    else:
        ref,_=reconcile(name,state,events)
        credit=-ref['funding']
    entries={(e['coin'],e['at']):e['qty'] for e in events
             if name in BASKETS and e['action']=='entry'}
    rows=[]
    for e in events:
        if e['action']=='exit':
            if entries:
                e=dict(e,qty=entries[e['coin'],e['at']])
            rows.append(trade(name,e))
    keys={(r['symbol'],r['side'],r['at']) for r in rows}
    require(len(keys)==len(rows)==state['closed'])
    for k in ('gross','net','fee','credit'):
        near(fsum(r[k] for r in rows),credit if k=='credit' else ref[k])
    return rows


def load(root:Path):
    rows=[]
    for name,pin in sorted(PINS.items()):
        folder=root/name
        require(json.loads((folder/'sha.json').read_text())==pin)
        state=json.loads((folder/'state.json').read_text())
        events=[e for f in sorted((folder/'events').glob('*.json')) for e in json.loads(f.read_text())]
        rows.extend(account(name,state,events))
    rows.sort(key=lambda r:(r['at'],r['symbol'],r['side'],r['account']))
    require(len(rows)==71 and len({r['account'] for r in rows})==17)
    payload=json.dumps(rows,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    require(sha256(payload).hexdigest()==DIGEST)
    return rows


if __name__=='__main__':
    print(len(load(Path(sys.argv[1]))),'closed trades verified')
