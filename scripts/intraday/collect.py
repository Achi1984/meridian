"""Frozen historical source selection for Meridian #2274. No account access."""
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import time
import urllib.request
import zipfile

UTC = timezone.utc
START = datetime(2026,11,24,tzinfo=UTC)
END = START+timedelta(days=28)


def sessions():
    import exchange_calendars as xc
    cal = xc.get_calendar('XNYS')
    days = cal.sessions_in_range('2026-11-24','2026-12-21')
    return {str(d.date()): (int(cal.session_open(d).timestamp()),
                            int((cal.session_close(d)-cal.session_open(d)).total_seconds()/60))
            for d in days}


def get(url):
    req = urllib.request.Request(url,headers={'User-Agent':'Meridian-research/1.0'})
    with urllib.request.urlopen(req,timeout=12) as res:
        return res.read()


def yahoo(symbol, start, end):
    import yfinance as yf
    frame = yf.Ticker(symbol).history(start=start,end=end,interval='1m',
                                      auto_adjust=False,actions=False,raise_errors=True)
    return [(int(t.timestamp()),r.Open,r.Close) for t,r in frame.iterrows()]


def read(symbol, schedule):
    ticks = {}
    conflicts = set()
    def add(rows):
        for t,o,c in rows:
            if t%60 or not all(math.isfinite(x) and x>0 for x in (o,c)):
                continue
            if t in ticks and ticks[t] != (o,c):
                conflicts.add(t)
            ticks[t] = o,c

    def request(fn):
        for i in range(2):
            try:
                add(fn())
                return
            except Exception as exc:
                print(symbol,type(exc).__name__,str(exc)[:105])
                time.sleep(1)

    if symbol.endswith('USDT'):
        for d in schedule:
            def archive():
                base = 'https://data.binance.vision/data/spot/daily/klines'
                raw = get(f'{base}/{symbol}/1m/{symbol}-1m-{d}.zip')
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    rows = csv.reader(io.StringIO(z.read(z.namelist()[0]).decode()))
                    return [(int(r[0])//1000000,float(r[1]),float(r[4])) for r in rows if r[0].isdigit()]
            request(archive)
    elif symbol.startswith('Coinbase:'):
        product = symbol.split(':')[1]
        for t,n in schedule.values():
            for offset in range(0,n,240):
                def candles():
                    a = t+60*offset
                    b = t+60*min(n,offset+240)
                    url = f'https://api.exchange.coinbase.com/products/{product}/candles?granularity=60&start={a}&end={b}'
                    return [(int(r[0]),float(r[3]),float(r[4])) for r in json.loads(get(url))]
                request(candles)
                time.sleep(.15)
    else:
        for i in range(4):
            start = START+timedelta(days=i*7)
            request(lambda:yahoo(symbol,start,start+timedelta(days=7)))
            time.sleep(.4)
    for t in conflicts:
        del ticks[t]
    return {d:[ticks.get(t+60*i) for i in range(n)] for d,(t,n) in schedule.items()}


def main():
    schedule = sessions()
    data = dict(sessions={d:n for d,(_,n) in schedule.items()},symbols={},bars={},coverage={})
    total = sum(data['sessions'].values())
    for name in ('NQ','ES','BTC','ETH','GC','SI','CL','DX'):
        candidates = [name+'=F']
        if name == 'DX':
            candidates.append('UUP')
        if name in ('BTC','ETH'):
            candidates = [name+'USDT','Coinbase:'+name+'-USD',name+'-USD']
        best = -1
        for symbol in candidates:
            panel = read(symbol,schedule)
            n = sum(v is not None for rows in panel.values() for v in rows)
            print('COVERAGE',name,symbol,n,total)
            data['coverage'][symbol] = n
            if n>best:
                data['bars'][name] = panel
                data['symbols'][name] = symbol
                best = n
            if n>=.90*total:
                break
        Path('inputs.json').write_text(json.dumps(data,allow_nan=False,separators=(',',':')))
    print('SHA256',hashlib.sha256(Path('inputs.json').read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
