"""WT156–160. One UTC month and one warmup day. No imputed prices."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json

from extra import DAY, BAR, stamp, index, collect, f, SHIFT, cascade, _klines, _validate
from supplemental import sample
from prints import _read


def _market(symbol, start, end, url, sources, failures):
    origin = start-DAY
    bars = [None]*((end-origin)//BAR)
    archive = url(symbol,'15m')
    try:
        monthly = {}
        for row in f.rows(archive,sources):
            t = f.ms(row[0])
            if t >= end:
                continue
            if t < start or t % BAR or t in monthly:
                raise ValueError('bad monthly grid')
            monthly[t] = _validate(row,t)
        for t,bar in monthly.items():
            bars[(t-origin)//BAR] = bar
    except collect.ERRORS as exc:
        failures[archive] = str(exc)
    days = [d for d in range(origin,end,DAY)
            if None in bars[(d-origin)//BAR:(d-origin)//BAR+96]]
    with ThreadPoolExecutor(4) as pool:
        for day,(daily,files,issue) in zip(days,pool.map(lambda d:_klines(symbol,d),days)):
            if issue:
                failures[issue[0]] = issue[1]
                continue
            sources.update(files)
            for k,bar in daily.items():
                j = k-index(origin)
                if bars[j] is not None and bars[j]!=bar:
                    raise ValueError('daily vs monthly conflict')
                bars[j] = bar
    return bars


def _funding(start,end,url,sources,failures):
    archive = url('SOL','fundingRate')
    grid,rates = {},{}
    def decode(records):
        for row in records:
            t,h,r = f.funding(row)
            if t in grid or not start<=t<end:
                raise ValueError('bad funding grid')
            grid[t],rates[96+(t-start)//BAR] = h,r
    try:
        decode(f.rows(archive,sources))
        missing = f.gaps(grid,start,end)
        return rates,{96+(t-start)//BAR for t in missing}
    except collect.ERRORS as exc:
        failures[archive] = str(exc)
        grid.clear()
        rates.clear()
    rest = ('https://fapi.binance.com/fapi/v1/fundingRate?symbol=SOLUSDT'
            f'&startTime={start}&endTime={end-1}&limit=1000')
    try:
        raw = _read(rest)
        records = json.loads(raw)
        if not records or len(records)>=1000 or any(r['symbol']!='SOLUSDT' for r in records):
            raise ValueError('invalid REST result')
        # REST reports no interval. Accept verified adjacent 4h or 8h timestamps.
        decode((r['fundingTime'],4,r['fundingRate']) for r in records)
        sources[rest] = sha256(raw).hexdigest()
    except collect.ERRORS as exc:
        failures[rest] = str(exc)
        rates.clear()
    gaps = set(range(96,96+(end-start)//BAR,16))-rates.keys()
    for j in rates:
        if j+32 in rates:
            gaps.discard(j+16)
    return rates,gaps


def load(year,month):
    if not (year==2021 or (year,month)==(2026,12)):
        raise ValueError('outside WT180 extension')
    start = stamp(year,month)
    end = stamp(year+month//12,month%12+1)
    origin = start-DAY
    shift = SHIFT-index(origin)
    sources,failures = {},{}
    def url(s,kind):
        return f.source(s+'USDT',month,kind).replace('-2026-',f'-{year}-')
    _,raw,source,digest,problem = collect._sample(('SOL',start))
    if digest:
        sources[source] = digest
    else:
        failures[source] = problem
    events = {k+shift:v for k,v in raw.items()}
    oi = {}
    if year==2021 and month<12:
        points = {(origin+j*BAR)*1000:j for k,v in events.items() if cascade(v) for j in (k,k+1)}
        if points:
            values,source,digest,problem = sample(('SOL',start,'derivative_ticker',set(points)))
            if digest:
                sources[source] = digest
                oi = {points[t]:value[1][0] for t,value in values.items()}
            else:
                failures[source] = problem
    else:
        for day in (start,start+DAY):
            _,values,files,issue = f._daily(('SOL',day))
            if issue:
                failures[issue[0]] = issue[1]
            else:
                sources.update(files)
                oi.update({k+shift:v for k,v in values.items()})
    bars = _market('SOL',start,end,url,sources,failures)
    btc = _market('BTC',start,start+2*DAY,url,sources,failures)
    rates,gaps = _funding(start,end,url,sources,failures)
    return dict(bars=bars,btc=btc,rates=rates,gaps=gaps,oi=oi,events=events,
                sources=sources,failures=failures)
