"""Research only. Long/cash signals, no order interfaces."""
import json
from math import isfinite
from pathlib import Path
from statistics import median
import time

GROUPS = {'stocks':'AAPL AXP BA CAT', 'sectors':'XLB XLE XLF XLI XLK XLP XLU XLV XLY',
          'country':'EWG EWJ EWY', 'market':'SPY'}
MODES = ('hold','trend','momentum','breakout')


def signal(bars, i, mode):
    if i < 51:
        raise ValueError('warmup')
    c = [b[3] for b in bars[i-51:i]]
    last = c[-1]
    if mode == 'hold':
        return True, False, None
    if mode == 'trend':
        above = last > sum(c[-20:])/20
        return above, not above, None
    atr = sum(max(bars[j][1],bars[j-1][3])-min(bars[j][2],bars[j-1][3])
              for j in range(i-14,i))/14
    if mode == 'momentum':
        avg = sum(c[-50:])/50
        return last > max(avg,c[-31]), last < avg or last < c[-31], 3*atr
    if mode == 'breakout':
        return last >= max(c[-21:-1]), last <= min(c[-11:-1]), 2*atr
    raise ValueError(mode)


def replay(bars, first, end, bull, mode, fee):
    cash = peak = previous = 1000.
    qty = costs = dd = 0.
    stop = None
    trades = 0
    phase = [0.,0.]
    for i in range(first,end):
        buy,sell,distance = signal(bars,i,mode)
        op,_,low,close = bars[i]
        px = None
        if qty and sell:
            px = op
        elif not qty and buy:
            qty = cash/(op*(1+fee))
            costs += qty*op*fee
            cash = 0.
            trades += 1
            stop = None if distance is None else op-distance
        if qty and px is None and stop is not None and low <= stop:
            px = min(op,stop)
        if qty and px is None and i == end-1:
            px = close
        if px is not None:
            costs += qty*px*fee
            cash = qty*px*(1-fee)
            qty = 0.
        equity = cash+qty*close
        phase[int(bull[i])] += equity-previous
        previous = equity
        peak = max(peak,equity)
        dd = max(dd,100*(1-equity/peak))
    return dict(net=cash-1000,dd=dd,cost=costs,trades=trades,weak=phase[0],strong=phase[1])


def envelope(o,h,l,c):
    if not (0 < l <= h and o > 0 and c > 0 and all(map(isfinite,(o,h,l,c)))):
        raise ValueError('bad prices')
    return o,max(h,o,c),min(l,o,c),c


def download(symbol):
    import yfinance as yf
    for attempt in range(3):
        try:
            df = yf.Ticker(symbol).history(start='2017-01-01',end='2026-01-01',
                auto_adjust=True,actions=False,raise_errors=True)
            data = {}
            for stamp,row in df.iterrows():
                d = stamp.date().isoformat()
                o,h,l,c = map(float,(row.Open,row.High,row.Low,row.Close))
                if d in data:
                    raise ValueError('invalid bar '+d)
                data[d] = envelope(o,h,l,c)
                if data[d] != (o,h,l,c):
                    print('RANGE',symbol,d,o,h,l,c)
            if not data:
                raise ValueError('empty')
            return data
        except Exception:
            if attempt == 2:
                raise
            time.sleep(3)


def main():
    import exchange_calendars as xc
    days = [d.date().isoformat() for d in xc.get_calendar('XNYS').sessions_in_range('2017-01-01','2025-12-31')]
    out,missing,raw = {},{},{}
    for symbol in ['SPY']+sum((g.split() for g in list(GROUPS.values())[:-1]),[]):
        try:
            data = download(symbol)
            if set(data) != set(days):
                raise ValueError('calendar mismatch '+str(sorted(set(data)^set(days))[:10]))
            raw[symbol] = [data[d] for d in days]
        except Exception as exc:
            missing[symbol] = str(exc)[:180]
            print('missing',symbol,missing[symbol])
    Path('inputs.json').write_text(json.dumps(dict(days=days,prices=raw,missing=missing)))
    if 'SPY' not in raw:
        raise ValueError('no reference')
    c = [v[3] for v in raw['SPY']]
    bull = [i>=200 and c[i-1]>sum(c[i-200:i])/200 for i in range(len(days))]
    for year in (2018,2022):
        first = next(i for i,d in enumerate(days) if int(d[:4])==year)
        end = next((i for i,d in enumerate(days) if int(d[:4])==year+4),len(days))
        panel = out[year] = {}
        for group,names in GROUPS.items():
            items = panel[group] = {}
            for symbol in names.split():
                if symbol not in raw:
                    continue
                rows = items[symbol] = {}
                for mode in MODES:
                    args = raw[symbol],first,end,bull,mode
                    rows[mode] = replay(*args,.001)
                    rows[mode]['double'] = replay(*args,.002)['net']
                    print('ROW',year,group,symbol,mode,json.dumps(rows[mode]))
            if len(items)==len(names.split()):
                for mode in MODES:
                    print('MED',year,group,mode,*[round(median(t[mode][k] for t in items.values()),2)
                          for k in ('net','double','dd','weak','strong')],
                          sum(t[mode]['net']>t['hold']['net'] for t in items.values()))
    Path('results.json').write_text(json.dumps(dict(panels=out,missing=missing),allow_nan=False))
    if missing:
        raise ValueError('incomplete universe')


if __name__ == '__main__':
    main()
