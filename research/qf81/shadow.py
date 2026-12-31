"""Public minute-level position estimates. No account writer, no execution."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'research/qf71'))
sys.path.insert(0,str(ROOT))
from observe import MIN, ARMS, fetch, now, paper, price, read
import wld

# Only the previously verified pure ledger implementations can be imported.
for folder,expected in [('reversal120','f8a25397ca6ff250ea8abbc2f2f174cd61d6974fe43c07fb1f7e1ab09fca5465'),
                        ('reversal240','855faa96b484e302e8797c2dfcb95359fc05140b1bada57e62bd40a84a1fbf20')]:
    if sha256((ROOT/'scripts'/folder/'paper.py').read_bytes()).hexdigest()!=expected:
        raise RuntimeError('ALGO implementation changed')
from scripts.reversal120 import paper as short
from scripts.reversal240 import paper as long

STEP={'ALGO':15*MIN,'WLD':30*MIN}
ROUTES={'ALGO:bars':'market/candles?instId=ALGO-USDT-SWAP&bar=15m&limit=300',
        'WLD:bars':'market/candles?instId=WLD-USDT-SWAP&bar=30m&limit=100',
        'rates':'public/funding-rate-history?instId=ALGO-USDT-SWAP&limit=100'}


def candles(data,asset,slot):
    step=STEP[asset]
    last=slot//step*step
    bars=[]
    for i,r in enumerate(data):
        t=int(r[0])
        o,h,l,c,v=map(price,[*r[1:5],r[5 if asset=='ALGO' else 6]])
        if (len(r)!=9 or t!=last-i*step or r[8]!=('1' if i else '0')
                or not l<=min(o,c)<=max(o,c)<=h):
            raise ValueError('invalid series')
        bars.append([t,o,h,l,c,v,i!=0])
    if not bars:
        raise ValueError('missing series')
    return bars[::-1]


def algo(state,bars,raw):
    engine={120:short,240:long}[state['minutes']]
    first=(state['next']-97*engine.BAR)//engine.DAY*engine.DAY
    end=bars[-1][0]+engine.BAR
    if state['next']!=state['observed_until'] or not first<state['next']<end:
        raise ValueError('invalid boundary')
    rates={}
    for row in raw:
        t=int(row['fundingTime'])
        if first<=t<end:
            if row['instId']!='ALGO-USDT-SWAP' or t in rates:
                raise ValueError('bad funding')
            rates[t]=float(row['realizedRate'])
    hours,=[h for h in (1,2,4,8) if set(rates)==set(range(first,end,h*60*MIN))]
    series=[dict(time=t,open=o,high=h,low=l,close=c,volume=v)
            for t,o,h,l,c,v,_ in bars if t>=first]
    if series[0]['time']!=first:
        raise ValueError('insufficient lookback')
    # Only the open of the current bar affects transitions. Discard its
    # provisional ledger, equity and fingerprint. Never save a paper state.
    model,events=engine.advance(state,series,rates,hours,'ALGO')
    p=model['position']
    pos=None if p is None else dict(start=p['at'],entry=p['entry'],qty=p['qty'],side=1)
    changes=[]
    for e in events:
        at=e.get('exit_time',e['at'])
        changes.append(dict(action=e['action'],at=at,side=1,provisional=at==bars[-1][0]))
    return pos,changes


def project(name,state,bars,rates):
    if name!='WLD':
        return algo(state,bars,rates)
    first=state['next_ms']
    prior=[b for b in bars if b[0]<first][-48:]
    if [b[2:4] for b in prior]!=state['bounds'] or prior[-1][4]!=state['last_close']:
        raise ValueError('WLD archive mismatch')
    return wld.project(state,[b for b in bars if b[0]>=first])


def get(key):
    start=now()
    try:
        if key.endswith(':mark'):
            return read(key)
        if key in ARMS:
            value=fetch('https://raw.githubusercontent.com/Achi1984/meridian/'+ARMS[key])
        else:
            body=fetch('https://www.okx.com/api/v5/'+ROUTES[key])
            if body['code']!='0':
                raise ValueError('api')
            value=body['data']
        return dict(request=start,received=now(),data=value)
    except Exception as exc:
        return dict(request=start,received=now(),error=type(exc).__name__)


def build(name,slot,inputs):
    asset=name.split('-')[0]
    keys=[name,asset+':bars',asset+':mark']+(['rates'] if asset=='ALGO' else [])
    end=max(inputs[k]['received'] for k in keys)
    for k in keys:
        d=inputs[k]
        if not slot<=d['request']<=d['received']<slot+MIN or 'error' in d or 'gap' in d:
            raise ValueError('missing or late '+k)
    mark=inputs[asset+':mark']
    if not slot<=mark['asof']<=mark['received']:
        raise ValueError('mark time')
    state=inputs[name]['data']
    base=paper(name,state)
    boundary=state['next_ms' if name=='WLD' else 'next']
    if not boundary<=base['asof']<=inputs[name]['received']:
        raise ValueError('paper time')
    bars=candles(inputs[asset+':bars']['data'],asset,slot)
    p,events=project(name,state,bars,inputs['rates']['data'] if asset=='ALGO' else None)
    value=price(mark['mark'])
    return dict(paper=base,boundary=boundary,paper_age_ms=end-base['asof'],
                bar=bars[-1],through=bars[-1][0]+STEP[asset],received=end,
                position=p,events=events,mark=value,mark_ms=mark['asof'],
                gross=p['qty']*value if p else 0.,
                open_move=p['side']*p['qty']*(value-p['entry']) if p else 0.)


def observe(source):
    start=now()
    slot=start//MIN*MIN
    keys=[*ARMS,*ROUTES,'ALGO:mark','WLD:mark']
    with ThreadPoolExecutor(len(keys)) as pool:
        inputs=dict(zip(keys,pool.map(get,keys)))
    clocks={k:{a:b for a,b in d.items() if a!='data'} for k,d in inputs.items()}
    for k,d in inputs.items():
        if 'data' in d:
            clocks[k]['digest']=sha256(json.dumps(d['data'],sort_keys=True).encode()).hexdigest()
    arms={}
    for name in ARMS:
        try:
            arms[name]=build(name,slot,inputs)
        except (ArithmeticError,ValueError,TypeError,KeyError,IndexError,AttributeError) as exc:
            arms[name]=dict(gap=str(exc)[:96])
    return dict(ms=slot,start=start,source=source,clocks=clocks,arms=arms,
                kind='provisional_model',eligible_for_qf71=False)


if __name__=='__main__':
    import time
    cli=argparse.ArgumentParser()
    cli.add_argument('--minutes',type=int,default=1,choices=range(1,91))
    cli.add_argument('--source',default='manual')
    args=cli.parse_args()
    first=now()
    target=first//MIN*MIN+(MIN if first%MIN>35000 else 0)
    for i in range(args.minutes):
        due=target+i*MIN
        while now()<due+8000:
            time.sleep(min(1,max(0,(due+8000-now())/1000)))
        if now()<due+MIN:
            print(json.dumps(observe(args.source),allow_nan=False,separators=(',',':')),flush=True)
