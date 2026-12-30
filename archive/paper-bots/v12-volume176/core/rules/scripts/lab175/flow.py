"""Public OKX evidence. Timestamps UTC ms. No account, order or private keys.

A liquidation sample covers only published SWAP messages after subscription.
It is not a census. Market snapshots cannot be backfilled into earlier bars.
Depth is contracts at the first 20 price levels. Trade flow is recent printed
taker turnover (price x contracts; contract multiplier cancels by market).
"""
from concurrent.futures import ThreadPoolExecutor
import json
from math import fsum,isfinite
import time
from urllib.parse import urlencode
from urllib.request import Request,urlopen

SYMBOLS={c:c+'-USDT-SWAP' for c in ('BTC','ETH','SOL')}
ARG=dict(channel='liquidation-orders',instType='SWAP')
ROOT='https://www.okx.com/api/v5/'


def now():
    return time.time_ns()//1000000


def check(ok):
    if not ok:
        raise ValueError('invalid or stale observation')


def number(v):
    x=float(v)
    check(isfinite(x) and x>0)
    return x


def fresh(t,clock,age):
    t=int(t)
    check(-1000<=clock-t<=age)
    return t


def get(path,**params):
    req=Request(ROOT+path+'?'+urlencode(params),headers={'User-Agent':'Meridian-Research/1','Accept':'application/json'})
    with urlopen(req,timeout=5) as response:
        payload=json.loads(response.read(2_000_000))
    check(payload['code']=='0' and isinstance(payload['data'],list))
    return payload['data']


def snapshot(symbol,oi,book,trades,clock):
    check(oi['instId']==symbol and oi['instType']=='SWAP' and book.get('instId',symbol)==symbol)
    oi_ts=fresh(oi['ts'],clock,60000)
    book_ts=fresh(book['ts'],clock,15000)
    levels={}
    for key,sign in [('asks',1),('bids',-1)]:
        side=[(number(row[0]),number(row[1])) for row in book[key][:20]]
        check(len(side)==20 and all(sign*(b[0]-a[0])>0 for a,b in zip(side,side[1:])))
        levels[key]=side
    ask,bid=levels['asks'][0][0],levels['bids'][0][0]
    check(ask>bid)
    bid_depth,ask_depth=[fsum(v for _,v in levels[k]) for k in ('bids','asks')]
    ids=set()
    times=[]
    values=[]
    for trade in trades:
        check(trade['instId']==symbol and trade['side'] in ('buy','sell'))
        uid=trade['tradeId']
        check(uid and uid not in ids)
        ids.add(uid)
        timestamp=int(trade['ts'])
        check(0<timestamp<=clock+1000)
        if timestamp<clock-60000:
            continue
        times.append(timestamp)
        values.append((trade['side'],number(trade['px'])*number(trade['sz'])))
    check(times and max(times)>=clock-15000)
    gross=number(fsum(x for _,x in values))
    return dict(status='ok',symbol=symbol,observed=clock,oi_ts=oi_ts,book_ts=book_ts,
                oi_contracts=number(oi['oi']),oi_usd=number(oi['oiUsd']),
                ask=ask,bid=bid,spread_bps=20000*(ask-bid)/(ask+bid),
                bid_depth=bid_depth,ask_depth=ask_depth,bid_fraction=bid_depth/(bid_depth+ask_depth),
                trades=len(values),trade_first=min(times),trade_last=max(times),
                buy_fraction=fsum(x for side,x in values if side=='buy')/gross)


def market(symbol):
    try:
        oi,=get('public/open-interest',instId=symbol,instType='SWAP')
        book,=get('market/books',instId=symbol,sz=20)
        trades=get('market/trades',instId=symbol,limit=100)
        return snapshot(symbol,oi,book,trades,now())
    except Exception as exc:
        return dict(status='error',symbol=symbol,observed=now(),error=type(exc).__name__)


def parse(packet,received,started):
    if not all(packet['arg'].get(k)==v for k,v in ARG.items()) or not isinstance(packet['data'],list):
        raise ValueError('unexpected argument or data')
    for group in packet['data']:
        symbol=group['instId']
        check(group['instType']=='SWAP' and symbol.endswith('-SWAP'))
        for event in group['details']:
            check(event['side'] in ('buy','sell'))
            ts=int(event['ts'])
            if ts<started:
                continue
            fresh(ts,received,30000)
            yield dict(symbol=symbol,ts=ts,side=event['side'],contracts=number(event['sz']),
                       bk_px=number(event['bkPx']),received=received)


def sample(ws,seconds=50):
    ws.send(json.dumps(dict(op='subscribe',args=[ARG])))
    ack=json.loads(ws.recv(timeout=5))
    if ack.get('event')!='subscribe' or not all(ack.get('arg',{}).get(k)==v for k,v in ARG.items()):
        raise ValueError('subscription '+str(ack)[:220])
    started=now()
    end=time.monotonic()+seconds
    events,other=[],[]
    seen=set()
    while True:
        remaining=end-time.monotonic()
        if remaining<=0:
            break
        try:
            raw=ws.recv(timeout=min(14,remaining))
        except TimeoutError:
            if time.monotonic()>=end:
                break
            ws.send('ping')
            raw=ws.recv(timeout=4)
        if raw=='pong':
            continue
        try:
            rows=list(parse(json.loads(raw),now(),started))
        except (ValueError,TypeError,KeyError) as err:
            raise ValueError('invalid public data '+str(raw)[:280]) from err
        for row in rows:
            key=tuple(row[k] for k in ('symbol','ts','side','contracts','bk_px'))
            if key not in seen:
                seen.add(key)
                (events if row['symbol'] in SYMBOLS.values() else other).append(row)
    return dict(status='ok' if seen else 'empty',started=started,ended=now(),events=events,
                other=other,count=len(events),other_count=len(other))


def stream():
    started=now()
    errors=[]
    try:
        from websockets.sync.client import connect
        for server in ('ws.okx.com:8443','ws.okx.com'):
            try:
                with connect('wss://'+server+'/ws/v5/public',open_timeout=4,close_timeout=1) as ws:
                    return dict(sample(ws),server=server)
            except Exception as exc:
                errors.append(type(exc).__name__+str(exc)[:330])
                if now()-started>10000:
                    break
    except ImportError:
        errors.append('ImportError')
    return dict(status='error',started=started,ended=now(),events=[],other=[],count=None,
                other_count=None,errors=errors)


def capture():
    started=now()
    with ThreadPoolExecutor(2) as workers:
        second=workers.submit(bybit)
        sample_result=stream()
        independent=second.result()
    with ThreadPoolExecutor(3) as pool:
        markets=dict(zip(SYMBOLS,pool.map(market,SYMBOLS.values())))
    return dict(started=started,ended=now(),markets=markets,liquidations=sample_result,bybit=independent)


def bybit_rows(packet,start,received):
    for item in packet['data']:
        symbol=item['s']
        check(symbol in ('BTCUSDT','ETHUSDT','SOLUSDT') and packet['topic']=='allLiquidation.'+symbol)
        check(item['S'] in ('Buy','Sell'))
        if int(item['T'])<start:
            continue
        yield dict(symbol=symbol,ts=fresh(item['T'],received,30000),received=received,
                   position='long' if item['S']=='Buy' else 'short',
                   size=number(item['v']),bankruptcy_price=number(item['p']))


def bybit():
    start=now()
    events=[]
    try:
        from websockets.sync.client import connect
        with connect('wss://stream.bybit.com/v5/public/linear',open_timeout=5,close_timeout=2) as ws:
            args=['allLiquidation.'+c+'USDT' for c in SYMBOLS]
            ws.send(json.dumps(dict(op='subscribe',args=args)))
            ack=json.loads(ws.recv(timeout=6))
            check(ack.get('op')=='subscribe' and ack.get('success') is True)
            start=now()
            until=time.monotonic()+50
            while time.monotonic()<until:
                try:
                    packet=json.loads(ws.recv(timeout=max(.001,min(15,until-time.monotonic()))))
                except TimeoutError:
                    if time.monotonic()<until:
                        ws.send('{"op":"ping"}')
                    continue
                if packet.get('op') in ('ping','pong'):
                    continue
                events.extend(bybit_rows(packet,start,now()))
        return dict(started=start,ended=now(),status='ok' if events else 'empty',events=events,count=len(events))
    except Exception as exc:
        return dict(started=start,ended=now(),status='error',events=[],count=None,error=type(exc).__name__)
