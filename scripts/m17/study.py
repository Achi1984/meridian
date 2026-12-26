"""Pinned integration rehearsal, never eligible as untouched data."""
import csv
import gzip
import hashlib
import io
import json
from datetime import date, datetime, timedelta, timezone
from math import isfinite, prod
from pathlib import Path

from selection import screen
from walk import walk_forward, DAY

ROOT = Path(__file__).resolve().parents[2]
PRICES = 'research/data/btc-eth-reversion-v1-input.json.gz'
PINS = {
    PRICES: '636b5287088bf11645e0cfbec1bf3c7fc6f117851305f82f5599d8f6e44e5c9e',
    'scripts/m1591/crypto_only.csv': 'bfface8ef1fbfb9c932adf631e8e25fa6f5c79c8162810309f2a6b762940265b',
    'scripts/m1594/results.csv': '11bad352563597a97502f36e78a6b716ee57b27f17413f4d38886a89060fa6bd',
}


def pinned(path):
    raw = (ROOT/path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[path]:
        raise ValueError(path)
    return raw


def daily(candles):
    opens = {}
    last = None
    for bar in candles:
        stamp = datetime.fromtimestamp(bar['openTime']/1000, timezone.utc)
        px = bar['open']
        if (stamp.year >= 2027 or not bar['closed'] or not isfinite(px) or px <= 0
                or (last and stamp-last != timedelta(hours=4))):
            raise ValueError('bad candle')
        last = stamp
        if stamp.hour == stamp.minute == stamp.second == stamp.microsecond == 0:
            opens[stamp.date()] = px
    return opens


def rows(opens, symbol):
    day = date(2020, 1, 1)
    prev = {}
    while day < date(2026, 7, 1):
        tomorrow = day + DAY
        change = opens[tomorrow]/opens[day]-1
        series = {}
        for length in (5, 10, 0):
            name = 'trend'+str(length) if length else symbol+'-hold'
            # A missing initial lookback means cash until enough history exists.
            prior = day - (length+1)*DAY
            active = int(not length or (prior in opens and opens[day-DAY] > opens[prior]))
            turnover = abs(active-prev.get(name, 0))
            closing = tomorrow.day == 1 and tomorrow.month in (1, 7)
            if closing:
                turnover += active*(1+change)
            prev[name] = 0 if closing else active
            series[name] = dict(gross=active*change, fees=turnover*.0007,
                                slippage=turnover*.0003, funding=0.)
        yield dict(day=str(day), signal_day=str(day-DAY), series=series)
        day = tomorrow


def historical():
    core, bybit = [list(csv.DictReader(io.StringIO(pinned(p).decode())))
                   for p in list(PINS)[1:]]
    out = []
    for r in core:
        if r['sample'] == 'crypto_only' and r['scope'] in ('core','held_back'):
            out.append(dict(sample=r['scope'], version=r['rule'], n=int(r['n']),
                            net=float(r['net']), ex_top=float(r['ex_pct']), stress=float(r['stress'])))
    for r in bybit:
        if r['case'] in ('M15.70','M15.71 HAUPTTEST'):
            out.append(dict(sample='bybit', version=r['case'].split()[0], n=int(r['n']),
                            net=float(r['net']), ex_top=float(r['ex_pct']), stress=None))
    for r in out:
        evidence = dict(r, untouched=False)
        r['reasons'] = screen([(r['version'], [], evidence)])[0][0]['reasons']
    return out


def run():
    data = json.loads(gzip.decompress(pinned(PRICES)))['candles']
    result = dict(historical=historical(), rehearsal={}, winners=[])
    for symbol in ('BTC-USDT','ETH-USDT'):
        version = symbol+'-rolling-v1'
        prices = daily(data[symbol])
        windows = walk_forward(rows(prices, symbol),
                               ['trend5','trend10'], symbol+'-hold')
        for w in windows:
            w['policy_version'] = version
        evidence = dict(version=version, untouched=False, start='2022-01-01',
                        end='2026-07-01', benchmark_id=symbol+'-hold')
        review, winners = screen([(version, windows, evidence)])
        result['winners'].extend(winners)
        result['rehearsal'][symbol] = dict(windows=windows, review=review[0],
            uninterrupted_hold=(prices[date(2026, 7, 1)]/prices[date(2022, 1, 1)]*.999-1-.001),
            compounded={k: prod(1+w[k] for w in windows)-1 for k in ('net','benchmark')},
            passed_windows=sum(w['net'] > max(0,w['benchmark']) and w['dd'] < w['benchmark_dd']
                               for w in windows))
    return result


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
