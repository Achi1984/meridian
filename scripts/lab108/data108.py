"""Public Binance USD-M archives, December 2024–November 2026.

Use 1d files for prior-month USDT turnover, keeping delisted contracts.
Eligibility uses no current-month bars. Load 15m candles and funding only
for ranked months, their neighbours and the static V12.102 comparison.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
from math import fsum, isfinite
from pathlib import Path
from threading import local
from urllib.parse import urlsplit, urlencode
from xml.etree import ElementTree
import json
import re
import sys
import time
import zipfile

import archive96
from archive96 import BAR, BASE, candle, funding, ms, rows
from panel102 import EXCLUDE, CORE, WRAPPERS, gaps, stamp, universe

MONTHS = [(2024,11),(2024,12)]+[(y,m) for y in (2025,2026) for m in range(1,13)]
DATES = [stamp(*x) for x in MONTHS]
START, TEST, END = stamp(2024,11,29), DATES[1], DATES[-1]
DAY = 96*BAR
POOL = local()
INDEX = 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision'
PREFIX = 'data/futures/um/monthly/klines/'
# Exclude identifiable non-crypto instruments, indices and pegs. Names are a proxy.
SKIP = EXCLUDE | set(('BTCDOM DEFI BLUEBIRD ALL COAIINDEX 1000SATSINDEX '
                      'USDP FDUSD USUALUSD USDX XUSD XAG XAU SILVER GOLD COPPER '
                      'CL BZ NG WTI BRENT SPX500 NAS100 AAPL NVDA TSLA META AMZN '
                      'AMD GOOGL MSFT INTC COIN PLTR MSTR CRCL QQQ SPY').split())
# Additional equity, ETF, commodity and ambiguous tickers from the two-year review.
SKIP.update('''AAOI ARM AXTI CBRS DELL DRAM EWY GLW HOOD KORU LITE MRVL MU MUU MVLL NATGAS NBIS SAMSUNG SKHY SKHYNIX SNDK SNXX SOXL SOXS SPCX TQQQ UNITREE ZHIPU SLX RKLB ORCL WDC AVGO BMNR BE CRWV INTW MINIMAX'''.split())
# Fixed alternate candidate list used only if the historical directory is inaccessible.
FALLBACK = """1000BONK 1000FLOKI 1000LUNC 1000RATS 1000SATS 1000XEC 1INCH AAVE ACE ACH ACT ADA AERO AEVO AGLD AI AIXBT AKT ALGO ALICE ALT ANKR APE API3 APT AR ARB ARKM ARPA ASTR ATOM AUCTION AVAX AXS BAKE BAL BAND BAT BCH BEL BICO BIGTIME BLUR BNB BNT BOME BSV BSW C98 CAKE CELO CELR CFX CHZ CKB COMP COTI CRV CTSI CYBER DASH DEXE DIA DOGE DOGS DOT DYDX DYM EGLD EIGEN ENA ENJ ENS EOS ETC ETH ETHFI FET FIL FLOW FLUX FTM FXS GALA GAS GLM GMT GMX GRT HBAR HFT HIVE HNT HOT ICP ICX ID IMX INJ IOTA IOTX JASMY JOE JST JTO JUP KAIA KAVA KDA KNC KSM LDO LINK LISTA LPT LQTY LRC LTC LUNA2 MAGIC MANA MASK MAV MEME MINA MKR MOVR NEAR NEO NFP NMR NOT OM OMG ONDO ONE ONG OP ORDI PENDLE PEOPLE PERP POL POLYX PONKE POWR PYTH QNT QTUM RARE RAY RDNT RENDER REN RLC ROSE RSR RUNE RVN S SAGA SAND SCR SEI SFP SKL SNX SOL SPELL STG STORJ STRK STX SUI SUPER SUSHI T TAO THETA TIA TNSR TON TRB TRX TWT UMA UNI USUAL VET W WAVES WIF WLD WOO XAI XLM XMR XRP XTZ XVG YFI YGG ZEC ZEN ZETA ZIL ZK ZRO ZRX""".upper().split()


class Absent(RuntimeError):
    pass


def get(url):
    u=urlsplit(url)
    cache=vars(POOL)
    for attempt in range(4):
        if u.netloc not in cache:
            cache[u.netloc]=HTTPSConnection(u.netloc,timeout=15)
        conn=cache[u.netloc]
        try:
            conn.request('GET',u.path+('?' + u.query if u.query else ''),
                         headers={'User-Agent':'Meridian-Archive/1.1'})
            r=conn.getresponse()
            raw=r.read(8_000_001)
            if r.status==404:
                raise Absent(url)
            if r.status!=200 or not 0<len(raw)<=8_000_000:
                raise OSError('HTTP '+str(r.status))
            return raw
        except (HTTPException,OSError) as exc:
            cache.pop(u.netloc).close()
            if attempt==3:
                raise RuntimeError(f'{url}: {exc}') from exc
            time.sleep(.5*2**attempt)


def directory():
    prefix=PREFIX
    marker=''
    result=set()
    for _ in range(20):
        q=urlencode(dict(delimiter='/',prefix=prefix,marker=marker))
        root=ElementTree.fromstring(get(INDEX+'?'+q))
        keys=[el.text for el in root.findall('{*}CommonPrefixes/{*}Prefix')]
        for key in keys:
            match=re.fullmatch(prefix+r'([A-Z0-9]+)USDT/',key)
            if match:
                result.add(match[1])
        if root.findtext('{*}IsTruncated')=='false':
            if len(result)<150:
                raise ValueError('incomplete archive index')
            return result
        marker=root.findtext('{*}NextMarker') or keys[-1]
    raise ValueError('archive index pagination')


def url(symbol,i,kind):
    section=f'fundingRate/{symbol}' if kind=='fundingRate' else f'klines/{symbol}/{kind}'
    year,month=MONTHS[i]
    return f'{BASE}/{section}/{symbol}-{kind}-{year}-{month:02d}.zip'


def turnover(series,i):
    lo,hi=DATES[i:i+2]
    values=[]
    for row in series:
        t=ms(row[0])
        value=float(row[7])
        if (t!=lo+len(values)*DAY or ms(row[6])!=t+DAY-1 or
                not isfinite(value) or value<=0):
            return None
        values.append(value)
    return fsum(values) if len(values)*DAY==hi-lo else None


def daily(c):
    sources,vol,errors={},{},{}
    for i in range(24):
        try:
            v=turnover(rows(url(c+'USDT',i,'1d'),sources),i)
            if v:
                vol[i]=v
        except Absent:
            continue
        except (ValueError,RuntimeError,zipfile.BadZipFile,IndexError) as exc:
            errors[i]=str(exc)
    return c,vol,sources,errors


def rank(volumes,i):
    pairs=[(c,series[i-1]) for c,series in volumes.items() if i-1 in series]
    return [c for c,v in sorted(pairs,key=lambda x:(-x[1],x[0]))[:100]]


def market(folder,c,months,existing=None):
    symbol=WRAPPERS.get(c,c)+'USDT'
    files,errors={},{}
    bars=[None]*((END-START)//BAR)
    rates,missing={},[]
    if existing is not None:
        raw=(folder/(c+'.json')).read_bytes()
        if sha256(raw).hexdigest()!=existing['sha256'] or symbol!=existing['symbol']:
            raise ValueError('archived market changed '+c)
        saved=json.loads(raw)
        bars=saved['bars']
        rates={int(k):v for k,v in saved['rates'].items()}
        missing=saved['gaps']
        files=existing['sources'].copy()
    archived=set(existing['months']) if existing else set()
    for i in sorted(set(months)-archived):
        lo,hi=DATES[i:i+2]
        try:
            chunk={}
            for row in rows(url(symbol,i,'15m'),files):
                t=ms(row[0])
                if t<lo or t>=hi or t in chunk:
                    raise ValueError('invalid timestamp')
                if t<START:
                    continue
                q=float(row[7])
                if q==0 and float(row[5])==0:
                    continue
                if not isfinite(q) or q<=0:
                    raise ValueError('quote volume')
                chunk[t]=dict(candle(row),quote=q)
            settled,grid={},{}
            for row in rows(url(symbol,i,'fundingRate'),files):
                t,h,r=funding(row)
                if not lo<=t<hi or t in grid:
                    raise ValueError('funding timestamp')
                if t>=START:
                    settled[t],grid[t]=r,h
            if not grid:
                raise ValueError('no settlements')
            first=min(grid)
            absent=gaps(grid,first,hi)
            for t,bar in chunk.items():
                if t>=first:
                    bars[(t-START)//BAR]=bar
            rates.update(settled)
            missing.extend(absent)
        except (ValueError,RuntimeError,IndexError,zipfile.BadZipFile,OverflowError) as exc:
            errors[i]=str(exc)
    count=sum(x is not None for x in bars)
    if not count:
        return c,None,errors
    data=dict(bars=bars,rates=rates,gaps=sorted(missing))
    raw=json.dumps(data,allow_nan=False,separators=(',',':')).encode()
    (folder/(c+'.json')).write_bytes(raw)
    return c,dict(sha256=sha256(raw).hexdigest(),symbol=symbol,sources=files,
                  bars=count,funding=len(rates),gaps=missing,months=sorted(archived.union(months))),errors


def main(folder):
    folder.mkdir(parents=True,exist_ok=True)
    if any(folder.iterdir()):
        raise ValueError('fresh folder required')
    # Standalone downloader. Keep persistent TLS connections per worker.
    archive96.download=get
    static=[c for _,c,_ in universe()[:50]]
    source=INDEX
    try:
        symbols=directory()
    except (ValueError,RuntimeError,ElementTree.ParseError,IndexError) as exc:
        print('Archive index unavailable:',exc,flush=True)
        symbols=set(FALLBACK)|{WRAPPERS.get(c,c) for c in static}
        source='fixed fallback, selection bias'
    reverse={v:k for k,v in WRAPPERS.items()}
    coins=sorted(symbols-SKIP-set(WRAPPERS)-{'GRAM'})
    print(source,len(coins),'candidate contracts',flush=True)
    vol,checks,errors={},{},{}
    with ThreadPoolExecutor(max_workers=24) as pool:
        for j,(coin,series,hashes,err) in enumerate(pool.map(daily,coins)):
            vol[reverse.get(coin,coin)]=series
            checks.update(hashes)
            if err:
                errors[coin]=err
            if j%40==0:
                print(j,'contracts scanned,',len(checks),'daily archives',flush=True)
    rankings={DATES[i]:rank(vol,i) for i in range(1,25)}
    (folder/'ranking-inputs.json').write_text(json.dumps(dict(
        source=source,volumes=vol,checksums=checks,errors=errors),sort_keys=True))
    print('Eligible monthly counts',[len(x) for x in rankings.values()],flush=True)
    if min(map(len,rankings.values()))<100:
        raise ValueError('insufficient monthly rank coverage')
    needed={c:set(range(25)) for c in static if c!='GRAM'}
    for i,ranking in enumerate(rankings.values(),1):
        for c in ranking:
            needed.setdefault(c,set()).update(range(i-1,min(25,i+2)))
    meta=dict(start=START,test_start=TEST,end_exclusive=END,exchange='Binance USD-M',
              source=source,rankings=rankings,candidates=static,markets={},excluded={},
              rank_method='prior full UTC month quote volume, ASCII USDT contracts, proxy exclusions',
              rank_errors=sum(map(len,errors.values())),universe_size=len(coins),
              excluded_static={'GRAM':'unverified migration'})
    print('Download',len(needed),'contracts with 15m bars and settlements',flush=True)
    with ThreadPoolExecutor(max_workers=20) as pool:
        for j,(c,m,err) in enumerate(pool.map(lambda c:market(folder,c,needed[c]),sorted(needed))):
            if m:
                meta['markets'][c]=m
            if err:
                meta['excluded'][c]=err
            if j%20==0:
                print(j,'contracts processed',flush=True)
    if any(meta['markets'].get(c,{}).get('bars',0)!=(END-START)//BAR for c in CORE):
        raise ValueError('incomplete core candles')
    (folder/'manifest.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
    print('Covered',len(meta['markets']),'contracts',flush=True)


if __name__=='__main__':
    main(Path(sys.argv[1]))
