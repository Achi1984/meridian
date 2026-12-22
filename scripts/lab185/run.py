"""Historical public data only. December is reported separately."""
from urllib.error import HTTPError
import json
import os
from pathlib import Path
import sys
from replay import BAR, DAY, MODES, replay, summarize, verdict, counts
from history import END, FIRST, depth, src, load


def funding(symbol, start, end, files):
    url = src.source(symbol,12,'fundingRate')
    rates = {}
    try:
        for row in src.rows(url,files):
            t,h,r = src.funding(row)
            if start <= t < end:
                if h != 8 or t in rates:
                    raise ValueError('funding cadence')
                rates[t] = r
    except RuntimeError as error:
        if isinstance(error.__cause__,HTTPError) and error.__cause__.code == 404:
            return None
        raise
    if sorted(rates) != list(range(start,end,8*src.HOUR)):
        raise ValueError('incomplete funding')
    return rates


def december(coin):
    start, end = END, END+20*DAY
    symbol = coin+'USDT'
    files, bars, buys = {}, [], {}
    for day in range(start-2*DAY,end,DAY):
        for i,row in enumerate(depth.archive(depth.url(symbol,'15m',day),files)):
            if not i and row[0].lower()=='open_time':
                continue
            bar = src.candle(row)
            if bar['time'] != day + BAR*(len(bars)%96):
                raise ValueError('candle grid')
            bars.append(bar)
            buys[bar['time']] = float(row[9])/bar['volume']
        if len(bars) != (day-start+3*DAY)//BAR:
            raise ValueError('missing day')
    rates = funding(symbol,start,end,files)
    features, evidence = depth.load(coin,start,end)
    for t, f in features.items():
        if f['buy_share'] is not None and f['buy_share'] != buys[t-BAR]:
            raise ValueError('taker mismatch')
    evidence['price_and_funding'] = files
    return bars,rates,features,evidence


def main(kind):
    annual = kind == 'annual'
    start,end = (FIRST,END) if annual else (END,END+20*DAY)
    sources,slots = {},[]
    for coin in ('BTC','ETH','SOL'):
        bars,rates,flow,evidence = (load if annual else december)(coin)
        complete = sum(None not in x.values() for x in flow.values())
        if not complete:
            raise ValueError('no complete features')
        sources[coin] = dict(evidence=evidence,complete=complete,funded=rates is not None)
        rows = replay(bars,rates,flow,start,end)
        slots.extend(dict(coin=coin,**r) for r in rows)
        print(coin, 'complete', complete, 'slots', len(rows), flush=True)
    funded = all(s['funded'] for s in sources.values())
    if not funded:
        for slot in slots:
            slot['outcomes'] = {k:(v[0],None) for k,v in slot['outcomes'].items()}
    summary = {k:(summarize if funded else counts)(slots,k) for k in MODES}
    result = dict(start=start,end=end,commit=os.environ['GITHUB_SHA'],sources=sources,
                  slots=slots,summary=summary,verdict='Explorativ' if annual else
                  (verdict(summary) if funded else 'Fundingarchiv fehlt – nur Ausführungen'))
    for k,v in summary.items():
        print(k,json.dumps(v))
    print(result['verdict'])
    Path(kind+'.json').write_text(json.dumps(result,allow_nan=False))


if __name__ == '__main__':
    main(sys.argv[1])
