"""V12.178 retrospective liquid universe. No portfolio or trading access.

The rank is measured now, after the replay window. Both survivorship and
look-ahead in universe selection are intentional limitations of this report.
Use only fully observed, identical-base USDT symbols on both venues.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPException
import json
from math import fsum,isfinite
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'v12'))
from maker108.feed108 import OKX
from lab175 import depth
from transfer import _load

DAY,BAR,STEP=depth.DAY,depth.BAR,depth.STEP
LIMIT=20
STABLE=set('USDT USDC USDS USD1 USDD DAI FRAX TUSD BUSD FDUSD PYUSD USDE USDF USDP USDG USDT0 USDC0 RLUSD GUSD USTC EURC EURT EUR USD'.split())
RULE=('Aktuell liquide OKX-USDT-Swaps nach tatsächlichem USDT-Umsatz der letzten '
      '96 abgeschlossenen Viertelstunden. Nur vollständige OKX- und Binance-USDT-Daten. '
      'Rückblickende Auswahl mit Überlebens- und Auswahlverzerrung, kein historischer Index.')
ERRORS=(ValueError,TypeError,KeyError,IndexError,ArithmeticError,OSError,HTTPException)


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()


def ranked(api):
    instruments=api.instruments()
    tickers=api._get('market/tickers',instType='SWAP')
    active={row['instId'] for row in tickers if row['instType']=='SWAP'}
    crypto={row['instId'] for row in api._get('public/instruments',instType='SWAP')
            if str(row.get('instCategory'))=='1'}
    active.intersection_update(crypto)
    end=api.now()//BAR*BAR
    candidates=sorted(c for c,s in instruments.items() if s in active and c not in STABLE)
    skipped={}

    def volume(c):
        try:
            # Ticker volCcy24h is base volume and vol24h is contract count.
            # Sum confirmed volCcyQuote instead, in USDT at actual prices.
            rows=api.bars(c,end,96)
            total=fsum(b['quote'] for b in rows)
            if not isfinite(total) or total<=0:
                raise ValueError('zero or invalid turnover')
            return total,None
        except ERRORS as exc:
            return None,str(exc)[:96]

    order=[]
    with ThreadPoolExecutor(5) as pool:
        for c,(total,reason) in zip(candidates,pool.map(volume,candidates)):
            if total is None:
                skipped[c]=reason
            else:
                order.append((c,total))
    order.sort(key=lambda pair:(-pair[1],pair[0]))
    return order,end,skipped


def features(coin,start,end):
    # lab175.depth.load intentionally accepts only BTC, ETH and SOL.
    # Reuse its strict parsers and frozen-side detector for the wider list.
    symbol=coin+'USDT'
    data={name:{} for name in ('15m','metrics','bookDepth')}
    files={}
    jobs=[(symbol,name,day) for day in range(end-DAY,start-2*DAY,-DAY) for name in data]
    def collect(result):
        kind,rows,hashes,errors=result
        if errors:
            raise ValueError(kind+' '+next(iter(errors.values())))
        files.update(hashes)
        data[kind].update(rows)
    collect(depth.part(jobs[0]))
    with ThreadPoolExecutor(3) as pool:
        for result in pool.map(depth.part,jobs[1:]):
            collect(result)
    books=depth.bids(data['bookDepth'])
    oi=data['metrics']
    by_time={}
    for t in range(start,end,BAR):
        recent,prior=oi.get(t-STEP),oi.get(t-STEP-BAR)
        change=recent/prior-1 if recent and prior else None
        row=dict(bid_share=books.get(t),buy_share=data['15m'].get(t-BAR),oi_change=change)
        for k,v in row.items():
            if v is None or not isfinite(v):
                raise ValueError(f'{k} gap at {t}')
        by_time[t]=row
    return by_time,dict(files=len(files),digest=digest(files),expected=len(by_time),
                        coverage={k:len(by_time) for k in ('bid_share','buy_share','oi_change','complete')})


def market(coin,start,end):
    try:
        b,r,_,hours=_load(coin+'-USDT-SWAP',start-8*DAY,end)
        if any(bar['volume']<=0 for bar in b):
            raise ValueError('zero-volume OKX bar')
        values,evidence=features(coin,start,end)
        evidence.update(okx_digest=digest([b,r]),funding_hours=hours,bars=len(b),funding=len(r))
        return (b,r,values,evidence),None
    except ERRORS as exc:
        return None,type(exc).__name__+' '+str(exc)[:128]


def load(start,end):
    if start%DAY or end-start!=24*DAY:
        raise ValueError('24 full UTC days required')
    deadline=time.monotonic()+19*60
    order,rank_end,excluded=ranked(OKX())
    if rank_end<end:
        raise ValueError('future window')
    order_hash=digest(order)
    selected=0
    print('V178 ranking',len(order),'turnover exclusions',len(excluded),flush=True)
    with ThreadPoolExecutor(3) as pool:
        for offset in range(0,min(75,len(order)),3):
            if time.monotonic()>deadline:
                break
            batch=order[offset:offset+3]
            jobs=[pool.submit(market,c,start,end) for c,_ in batch]
            for rank,((coin,turnover),job) in enumerate(zip(batch,jobs),offset+1):
                result,reason=job.result()
                if result is None:
                    excluded[coin]=reason
                    print('V178 skip',coin,reason,flush=True)
                    continue
                selected+=1
                b,r,values,evidence=result
                evidence.update(rule=RULE,rank=rank,eligible_rank=selected,rank_end=rank_end,
                                turnover_usdt=turnover,ranked=len(order),rank_digest=order_hash,
                                excluded=excluded.copy())
                print('V178 selected',selected,coin,rank,flush=True)
                yield coin,b,r,values,evidence
                if selected==LIMIT:
                    return
    raise ValueError(f'only {selected} verified markets, no partial V178 ranking')
