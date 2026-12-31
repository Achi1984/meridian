"""Public read-only observations. No private endpoints or trading credentials."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
import argparse, json, math, subprocess, time

MIN=60000
ARMS={'ALGO-120':'v12-algo-120/state.json','ALGO-240':'v12-algo-240/state.json',
      'WLD':'paper-dashboard-data/wld-breakout-forward.json'}
ASSETS=('ALGO','WLD')
CAP=D(10)/D('0.055')


def now():
    return time.time_ns()//1000000


def fetch(url):
    return json.loads(subprocess.check_output(['curl','-fsS','--max-time','14',url]))


def num(x):
    if isinstance(x,bool) or not math.isfinite(float(x)):
        raise ValueError('number')
    return float(x)


def price(x):
    x=num(x)
    if x<=0:
        raise ValueError('price')
    return x


def book(data,asset):
    unit,stake=(D(10),CAP) if asset=='ALGO' else (D(1),D(100))
    result={}
    for side in ('asks','bids'):
        levels=data[side]
        if len(levels)!=20:
            raise ValueError('depth')
        prev=None
        spent=qty=D(0)
        clean=[]
        for r in levels:
            p,n=map(D,r[:2])
            if not all(v.is_finite() and v>0 for v in (p,n)) or n!=int(n):
                raise ValueError('invalid level')
            if prev is not None and (p<=prev if side=='asks' else p>=prev):
                raise ValueError('unordered')
            clean.append([str(p),str(n)])
            take=min(n, (stake-spent)//(p*unit))
            spent+=take*p*unit
            qty+=take
            prev=p
        best=D(clean[0][0])
        result[side]=dict(levels=clean,lots=int(qty),notional=float(spent),
                          impact_bp=float(abs(spent/(qty*unit*best)-1)*10000) if qty else None)
    a,b=(D(result[k]['levels'][0][0]) for k in ('asks','bids'))
    if b>=a:
        raise ValueError('crossed')
    result.update(spread_bp=float(20000*(a-b)/(a+b)),fill=None,actual_slippage=None)
    return result


def paper(name,d):
    if name=='WLD':
        if d['orders_placed'] is not False or d['mode']!='forward_paper' or d['instrument']!='WLD-USDT-SWAP':
            raise ValueError('source')
        a=d['accounts']['baseline']
        p=a['position']
        count=a['trades']
        net=math.fsum(num(x['net']) for x in a['ledger'])
        if count!=len(a['ledger']) or not math.isclose(net,num(a['net']),abs_tol=1e-6):
            raise ValueError('ledger')
        stamp=d['observed_ms']
        pos=None if p is None else dict(start=p['entryAt'],side=p['side'],entry=price(p['entryFill']),qty=price(p['quantity']))
    else:
        if (d['live'] is not False or d['mode']!='paper' or d['market']!='ALGO-USDT-SWAP'
                or d['minutes']!=int(name[-3:]) or d['version']!=('V12.61' if name=='ALGO-120' else 'V12.67')):
            raise ValueError('source')
        p=d['position']
        stamp=d['observed_until']
        count=d['closed']
        pos=None if p is None else dict(start=p['at'],side=1,entry=price(p['entry']),qty=price(p['qty']))
        net=num(d['cash'])-num(d['initial'])
        if p is not None:
            net+=num(p['entry_fee'])+num(p['funding'])
        if not math.isclose(net,num(d['net']),abs_tol=1e-6):
            raise ValueError('net')
    if type(count)!=int or count<0 or type(stamp)!=int or stamp<=0:
        raise ValueError('clock')
    if pos and (type(pos['start'])!=int or not 0<pos['start']<=stamp or pos['side'] not in (-1,1)):
        raise ValueError('position')
    return dict(asof=stamp,position=pos,net=net,closed=count)


def read(key):
    start=now()
    try:
        if key in ARMS:
            d=fetch('https://raw.githubusercontent.com/Achi1984/meridian/'+ARMS[key])
            end=now()
            v=paper(key,d)
        else:
            asset,kind=key.split(':')
            instrument=asset+'-USDT-SWAP'
            route={'book':'market/books?instId='+instrument+'&sz=20',
                   'mark':'public/mark-price?instType=SWAP&instId='+instrument}[kind]
            d=fetch('https://www.okx.com/api/v5/'+route)
            end=now()
            if d['code']!='0':
                raise ValueError('api')
            obj,=d['data']
            if kind=='mark' and obj['instId']!=instrument:
                raise ValueError('instrument')
            v=book(obj,asset) if kind=='book' else dict(mark=price(obj['markPx']))
            v['asof']=int(obj['ts'])
        return dict(request=start,received=end,**v)
    except Exception as e:
        return dict(request=start,received=now(),gap=type(e).__name__)


KEYS=[a+':'+k for a in ASSETS for k in ('mark','book')]+list(ARMS)


def assess(ms,obs):
    gaps=[]
    end=max(v['received'] for v in obs.values()) if obs else ms
    for k in KEYS:
        v=obs.get(k,{})
        if 'asof' not in v:
            gaps.append(k+':missing')
        elif not ms<=v['request']<=v['received']<ms+MIN:
            gaps.append(k+':late')
        elif k in ARMS:
            if not v['asof']<=v['received'] or end-v['asof']>300000:
                gaps.append(k+':stale')
        elif not ms<=v['asof']<=v['received']:
            gaps.append(k+':clock')
    return gaps


def sample(source):
    start=now()
    slot=start//MIN*MIN
    with ThreadPoolExecutor(7) as pool:
        obs=dict(zip(KEYS,pool.map(read,KEYS)))
    gaps=assess(slot,obs)
    return dict(schema=1,source=source,start=start,ms=slot,obs=obs,gaps=gaps,quality=not gaps)


def loop(count,source,emit):
    if not 1<=count<=90:
        raise ValueError('duration')
    first=now()
    target=first//MIN*MIN+(MIN if first%MIN>35000 else 0)
    for i in range(count):
        due=target+i*MIN+5000
        while now()<due:
            time.sleep(min(1,(due-now())/1000))
        if now()>=due+MIN-5000:
            continue
        emit(sample(source))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--minutes',type=int,default=1)
    parser.add_argument('--source',default='manual')
    args=parser.parse_args()
    loop(args.minutes,args.source,lambda row:print(json.dumps(row,separators=(',',':'),allow_nan=False),flush=True))
