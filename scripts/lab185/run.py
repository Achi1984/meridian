"""Historical public data only. December is reported separately."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from replay import BAR, DAY, MODES, replay, summarize, verdict
from history import END, FIRST, depth, src, load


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
    url = (f'https://fapi.binance.com/fapi/v1/fundingRate?symbol={symbol}'
           f'&startTime={start}&endTime={end-1}&limit=1000')
    raw = depth.fetch(url)
    files[url] = sha256(raw).hexdigest()
    rates = {}
    for row in json.loads(raw):
        t,_,r = src.funding([row['fundingTime'],8,row['fundingRate']])
        if row['symbol'] != symbol or t in rates:
            raise ValueError('funding identity')
        rates[t] = r
    if sorted(rates) != list(range(start,end,8*src.HOUR)):
        raise ValueError('expected complete 8h funding')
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
        sources[coin] = dict(evidence=evidence,complete=complete)
        rows = replay(bars,rates,flow,start,end)
        slots.extend(dict(coin=coin,**r) for r in rows)
        print(coin, 'complete', complete, 'slots', len(rows), flush=True)
    summary = {k:summarize(slots,k) for k in MODES}
    result = dict(start=start,end=end,commit=os.environ['GITHUB_SHA'],sources=sources,
                  slots=slots,summary=summary,verdict='Explorativ' if annual else verdict(summary))
    for k,v in summary.items():
        print(k,json.dumps(v))
    print(result['verdict'])
    Path(kind+'.json').write_text(json.dumps(result,allow_nan=False))


if __name__ == '__main__':
    main(sys.argv[1])
