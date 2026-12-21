"""USD-M futures, static top 50 from the flagged-stale Meridian snapshot.

Run: python3 scripts/lab102/panel102.py historical
Never substitute a lower-ranked coin for an unavailable market. Missing
settlements are quarantined via gaps, not credited as zero by the caller.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

from archive96 import BAR, HOUR, candle, funding, ms, rows, source

RANKS = Path(__file__).resolve().parents[1]/'alt_lab'/'ranks.json'
EXCLUDE = set(('BTC USDT USDC FIGR_HELOC USDS USDE DAI RLUSD XAUT USDG USYC PYUSD BUIDL '
               'USDY EURSAFO USD1 U USDF PAXG OUSD USDD BFUSD USDGO USTB SOFID EURCV GHO '
               'JAAA USD0 EURC TUSD EUTBL').split())
CORE = ('ALGO','ICP','ENA','LTC','ETC')
WRAPPERS = {'SHIB':'1000SHIB', 'PEPE':'1000PEPE'}
MONTHS = [(2025,11),(2025,12)]+[(2026,m) for m in range(1,13)]


def stamp(y,m,d=1):
    return int(datetime(y,m,d,tzinfo=timezone.utc).timestamp()*1000)


START, TEST, END = stamp(2025,11,29),stamp(2025,12),stamp(2026,12)


def universe():
    ranks=json.loads(RANKS.read_text())
    if [r[0] for r in ranks]!=list(range(1,101)):
        raise ValueError('incomplete rank source')
    selected=[(rank,c,ident) for rank,ident,c,*_ in ranks if c not in EXCLUDE][:50]
    names=[c for _,c,_ in selected]
    if len(set(names))!=50 or not all(re.fullmatch('[A-Z0-9]+',c) for c in names):
        raise ValueError('ambiguous symbols')
    return selected+[(rank,c,ident) for rank,ident,c,*_ in ranks if c in CORE and c not in names]


def gaps(grid,start=START,end=END):
    # Missing opening or terminal series cannot be bounded safely.
    if start not in grid or max(grid)>=end:
        raise ValueError('incomplete settlement boundaries')
    missing=set()
    last=start
    for t in sorted(grid)[1:]+[end]:
        before,after=grid[last],grid.get(t,grid[last])
        distance=t-last
        if distance!=after*HOUR:
            # At a shared boundary the row may quote the new interval.
            shared=(distance==before*HOUR and t%(max(before,after)*HOUR)==0)
            if not shared:
                step=min(before,after)*HOUR
                if distance%step:
                    raise ValueError('unresolved funding cadence')
                missing.update(range(last+step,t,step))
        last=t
    if len(missing)>48:
        raise ValueError('excessive funding gaps')
    return sorted(missing)


def market(coin):
    if coin=='GRAM':
        raise ValueError('the-open-network ticker migration, unverified contract continuity')
    symbol=WRAPPERS.get(coin,coin)+'USDT'
    files,bars,rates,intervals={},[],{},{}
    for (year,m),nxt in zip(MONTHS,MONTHS[1:]):
        lo,hi=stamp(year,m),stamp(*nxt)
        def url(kind):
            return source(symbol,m,kind).replace('-2026-',f'-{year}-')
        for row in rows(url('15m'),files):
            t=ms(row[0])
            if not lo<=t<hi:
                raise ValueError(f'wrong month at {t}')
            if t<START:
                continue
            if t!=START+len(bars)*BAR:
                raise ValueError(f'candle gap or duplicate at {t}')
            bars.append(candle(row))
        for row in rows(url('fundingRate'),files):
            t,h,r=funding(row)
            if not lo<=t<hi:
                raise ValueError(f'funding outside source month at {t}')
            if t<START:
                continue
            if t in rates:
                raise ValueError(f'duplicate settlement at {t}')
            rates[t],intervals[t]=r,h
    if len(bars)!=(END-START)//BAR:
        raise ValueError('incomplete candle history')
    missing=gaps(intervals)
    return dict(bars=bars,rates=rates,gaps=missing),dict(
        symbol=symbol,sources=files,bars=len(bars),funding=len(rates),gaps=missing)


def main(folder):
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    if any(folder.iterdir()):
        raise ValueError('fresh output folder required')
    batch=universe()
    manifest=dict(exchange='Binance USD-M',start=START,test_start=TEST,end_exclusive=END,
                  rank_source='Meridian 2026-12-21 04:57 UTC, first page flagged stale',
                  rank_sha256=sha256(RANKS.read_bytes()).hexdigest(),
                  candidates=[c for _,c,_ in batch[:50]],markets={},excluded={})

    def collect(item):
        rank,c,ident=item
        try:
            panel,meta=market(c)
            raw=json.dumps(panel,separators=(',',':'),allow_nan=False).encode()
            (folder/(c+'.json')).write_bytes(raw)
            print(c,'bars',meta['bars'],'settlements',meta['funding'],'gaps',meta['gaps'],flush=True)
            return c,dict(**meta,rank=rank,id=ident,sha256=sha256(raw).hexdigest()),None
        except (ValueError,RuntimeError,IndexError,zipfile.BadZipFile,OverflowError) as e:
            print(c,'excluded',str(e),flush=True)
            return c,None,str(e)

    with ThreadPoolExecutor(max_workers=10) as pool:
        for coin,meta,reason in pool.map(collect,sorted(batch,key=lambda x:x[1] not in CORE)):
            if meta is not None:
                manifest['markets'][coin]=meta
            else:
                manifest['excluded'][coin]=reason
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    print('covered',len(manifest['markets']),'of',len(batch))
    if not set(CORE)<=manifest['markets'].keys():
        raise ValueError('incomplete core panel')


if __name__=='__main__':
    main(sys.argv[1])
