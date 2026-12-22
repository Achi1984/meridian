"""V12.186–190. Historical only, no account, state, or execution interface."""
from concurrent.futures import ThreadPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
import json
from math import fsum, isfinite
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lab185'))
import replay
import history
from history import BAR, DAY, depth, src

MIN = 60000
COINS = ('BTC', 'ETH', 'SOL')
OHLC = ('open', 'high', 'low', 'close')


def year_loader(end):
    # V177 reads its calendar from module globals. Use a private instance,
    # leaving the original and the other year's constants unchanged.
    spec = spec_from_file_location('panel190', history.__file__)
    panel = module_from_spec(spec)
    spec.loader.exec_module(panel)
    panel.END, panel.FIRST, panel.START = end, end-365*DAY, end-373*DAY
    return panel


def minute_day(task):
    coin, day = task
    url = depth.url(coin+'USDT', '15m', day).replace('15m', '1m')
    hashes, rows = {}, {}
    for i, row in enumerate(depth.archive(url, hashes)):
        if not i and row[0].lower() == 'open_time':
            continue
        t = src.ms(row[0])
        o,h,l,c = map(float, row[1:5])
        if (t != day+len(rows)*MIN or src.ms(row[6]) != t+MIN-1
                or not (0 < l <= min(o,c) <= max(o,c) <= h and isfinite(h))):
            raise ValueError(f'bad minute {coin} {t}')
        rows[t] = dict(time=t, open=o, high=h, low=l, close=c)
    if len(rows) != 1440:
        raise ValueError(f'incomplete minutes {coin} {day}')
    return rows, hashes


def aggregate(rows):
    return dict(time=rows[0]['time'], open=rows[0]['open'], close=rows[-1]['close'],
                high=max(b['high'] for b in rows), low=min(b['low'] for b in rows))


def delayed(minutes, bars, side, limit, rates, delay):
    first = bars[0]
    block = [minutes[first['time']+i*MIN] for i in range(15)]
    check = aggregate(block)
    if any(check[k] != first[k] for k in OHLC):
        raise ValueError('inconsistent 1m/15m OHLC')
    # No fills or stops before posting. The original slot's expiry is fixed.
    remaining = [aggregate(block[delay:]), *bars[1:]]
    return replay.trade('cost', side, limit, remaining, rates)


def slots_for(coin, bars, rates, flow, evidence, start, end, latency):
    # Reuse the complete clock, including slots rejected by the cost hurdle.
    slots = [s for s in replay.replay(bars,rates,flow,start,end) if 'cost' in s['outcomes']]
    minutes, files = {}, {}
    if latency:
        tasks = sorted({(coin,s['at']//DAY*DAY) for s in slots})
        with ThreadPoolExecutor(4) as pool:
            for block, hashes in pool.map(minute_day, tasks):
                minutes.update(block)
                files.update(hashes)
        evidence['minute_files'] = files
    for s in slots:
        j = (s['at']-bars[0]['time'])//BAR
        limit = bars[j-1]['close']
        change = limit/bars[j-97]['close']-1
        out = s['outcomes']
        side = out['taker'][1]['side']
        group = out['cost'][0]
        if group == 'cross' and bars[j]['open'] == limit:
            group = 'equal'
        s.update(coin=coin, limit=limit, group=group, change=change,
                 regime='up' if change >= .02 else 'down' if change <= -.02 else 'range')
        s['outcomes'] = dict(taker=out['taker'], maker=out['cost'])
        if latency:
            for delay in (1,5):
                s['outcomes'][f'wait{delay}'] = delayed(
                    minutes,bars[j:j+16],side,limit,rates,delay)
    return slots


def stats(slots, mode, size):
    # Reprice V185's fixed 1/12 notional to one quarter of 1/N.
    factor = 3/size
    trades = [r for s in slots for status,r in [s['outcomes'][mode]] if status=='fill']
    net = fsum(r['net'] for r in trades)*factor
    cost = fsum(r['cost'] for r in trades)*factor
    winners = sorted((r['net'] for r in trades if r['net']>0), reverse=True)[:3]
    return dict(signals=len(slots), fills=len(trades), net=net, cost=cost, stress=net-cost,
                without3=net-factor*fsum(winners),
                funding=fsum(r['funding'] for r in trades)*factor)


def report(slots, coins, latency):
    def subset(key,value):
        return [s for s in slots if s[key]==value]
    modes = ['taker','maker'] + (['wait1','wait5'] if latency else [])
    groups = {k:stats(subset('group',k),'taker',len(coins))
              for k in ('fill','equal','cross','miss')}
    return dict(total={k:stats(slots,k,len(coins)) for k in modes},
                taker_by_maker=groups,
                markets={c:stats(subset('coin',c),'maker',len(coins)) for c in coins},
                phases={k:stats(subset('regime',k),'maker',len(coins))
                        for k in ('up','down','range')})


def main(kind):
    wide = kind=='twenty'
    if wide:
        import universe
        end = history.END+20*DAY
        start = end-24*DAY
        markets = universe.load(start,end)
    else:
        end = history.END-(365*DAY if kind=='older' else 0)
        start = end-365*DAY
        loader = year_loader(end)
        markets = ((c,*loader.load(c)) for c in COINS)
    sources, slots = {}, []
    for c,b,r,f,e in markets:
        if c in sources or not e['coverage']['complete']:
            raise ValueError('duplicate or empty market')
        sources[c] = e
        slots.extend(slots_for(c,b,r,f,e,start,end,not wide))
    if len(sources) != (20 if wide else 3):
        raise ValueError('partial comparison')
    summary = report(slots, sources, not wide)
    for key,value in summary.items():
        print(key,json.dumps(value))
    doc = dict(start=start,end=end,commit=os.environ['GITHUB_SHA'],sources=sources,
               slots=slots,summary=summary,raw_notional=replay.NOTIONAL,
               monetary_scale=3/len(sources))
    Path(kind+'.json').write_text(json.dumps(doc,allow_nan=False))


if __name__ == '__main__':
    main(sys.argv[1])
