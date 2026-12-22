"""Public OKX USDT swap observations only. All times are UTC milliseconds.
Book and trade sizes are converted from contracts to units of base currency.
Never replace missing prints with candle extrema or missing funding with zero.
"""
from functools import wraps
from http.client import HTTPException
import json
from math import isfinite
import re
from threading import Lock
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BAR = 900_000
HOUR = 4 * BAR


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(value):
    x = float(value)
    require(isfinite(x) and x > 0, 'non-positive or non-finite market data')
    return x


def checked(fn):
    @wraps(fn)
    def read(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (IndexError, TypeError, KeyError, OverflowError, AttributeError) as exc:
            raise ValueError('invalid OKX data in ' + fn.__name__) from exc
    return read


class OKX:
    def __init__(self):
        self._spec = None
        self._clock = None
        self._lock = Lock()
        self._next = {}

    def _get(self, path, **params):
        url = 'https://www.okx.com/api/v5/' + path + ('?' + urlencode(params) if params else '')
        for attempt in range(3):
            with self._lock:
                now = time.monotonic()
                due = max(now, self._next.get(path, 0))
                self._next[path] = due + (0.06 if path == 'market/candles' else 0.12)
            time.sleep(due - now)
            try:
                with urlopen(Request(url,headers={'User-Agent':'Meridian-Paper/1.0','Accept':'application/json'}), timeout=9) as response:
                    packet = json.load(response)
                if packet.get('code') == '0' and isinstance(packet.get('data'), list):
                    return packet['data']
                if packet.get('code') != '50011' or attempt == 2:
                    raise ValueError(f"OKX {path} code {packet.get('code')}")
            except (OSError, HTTPException, json.JSONDecodeError) as exc:
                if attempt == 2 or (isinstance(exc, HTTPError) and exc.code in (403, 451)):
                    raise ValueError('OKX unavailable ' + path) from exc
            time.sleep(2 ** attempt)
        raise ValueError('OKX unavailable ' + path)

    @checked
    def now(self):
        if self._clock is None or time.monotonic() - self._clock[1] > 120:
            before = time.monotonic()
            ts = int(self._get('public/time')[0]['ts'])
            after = time.monotonic()
            require(after - before < 5 and abs(time.time()*1000 - ts) < 10_000, 'clock skew')
            self._clock = ts, (before + after) / 2
        timestamp, base = self._clock
        return timestamp + round(1000 * (time.monotonic() - base))

    @checked
    def instruments(self):
        if self._spec is None:
            specs = {}
            for row in self._get('public/instruments', instType='SWAP'):
                coin = row['ctValCcy']
                if not (row['state'] == 'live' and row['ctType'] == 'linear'
                        and row['settleCcy'] == 'USDT' and re.fullmatch('[A-Z0-9]+', coin)
                        and row['instId'] == coin + '-USDT-SWAP'):
                    continue
                require(coin not in specs and float(row.get('ctMult') or 1) == 1, 'contract')
                ct = number(row['ctVal'])
                specs[coin] = dict(instId=row['instId'], ctVal=ct, tick=number(row['tickSz']),
                                   lot=number(row['lotSz'])*ct, minimum=number(row['minSz'])*ct)
            require(specs, 'no linear swaps')
            self._spec = specs
        return {key: val['instId'] for key, val in self._spec.items()}

    def _contract(self, coin):
        if self._spec is None:
            self.instruments()
        require(coin in self._spec, 'unknown OKX swap ' + coin)
        return self._spec[coin]

    def tick(self, coin):
        return self._contract(coin)['tick']

    def lot(self, coin):
        return self._contract(coin)['lot']

    def minimum(self, coin):
        return self._contract(coin)['minimum']

    @checked
    def bars(self, coin, end, count=97):
        require(end % BAR == 0 and end <= self.now() and 1 <= count <= 300, 'candle cutoff')
        symbol = self._contract(coin)['instId']
        rows = self._get('market/candles', instId=symbol, bar='15m', after=end, limit=count)
        require(len(rows) == count, 'missing candles ' + coin)
        bars = []
        for i, row in enumerate(reversed(rows)):
            ts = end - (count-i)*BAR
            require(int(row[0]) == ts and row[8] == '1', 'unconfirmed or misaligned candle')
            o, h, l, c = map(number, row[1:5])
            v, q = map(float, row[6:8])
            require(l <= min(o,c) <= max(o,c) <= h and v >= 0 and q >= 0
                    and isfinite(v+q) and (v == 0) == (q == 0), 'candle data')
            bars.append(dict(time=ts, open=o, high=h, low=l, close=c, volume=v, quote=q))
        return bars

    @checked
    def book(self, coin):
        spec = self._contract(coin)
        data = self._get('market/books', instId=spec['instId'], sz=100)[0]
        now, ts = self.now(), int(data['ts'])
        require(-1000 <= now-ts <= 30_000, 'stale or future depth')
        book = dict(time=max(now, ts), T=ts, instId=spec['instId'], ctVal=spec['ctVal'],
                    seqId=data.get('seqId'))
        for key, sign in [('asks', 1), ('bids', -1)]:
            levels = [[number(x[0]), number(x[1])*spec['ctVal']] for x in data[key]]
            require(levels and all(sign*(b[0]-a[0]) > 0 for a,b in zip(levels, levels[1:])),
                    'empty or unordered book')
            book[key] = levels
        require(book['bids'][0][0] < book['asks'][0][0], 'crossed depth')
        return book

    @checked
    def trades(self, coin, start, end):
        """Inclusive interval. Start with timestamp, continue by ID to preserve ties."""
        spec = self._contract(coin)
        require(0 <= end-start < HOUR and end < self.now() < start+80*24*HOUR, 'trade window')
        query = dict(type='2', after=end+1)
        result = []
        for _ in range(3000):
            rows = self._get('market/history-trades', instId=spec['instId'], limit=100, **query)
            require(rows, 'missing trade boundary ' + coin)
            for row in rows:
                t, uid = int(row['ts']), int(row['tradeId'])
                require(row['instId'] == spec['instId'] and t <= end and uid > 0
                        and row['side'] in ('buy','sell'), 'wrong print')
                if result:
                    require(t <= result[-1]['T'] and uid < result[-1]['a'], 'reordered prints')
                if t < start:
                    return result[::-1]
                result.append(dict(T=t, a=uid, p=str(number(row['px'])),
                                   q=str(number(row['sz'])*spec['ctVal']), m=row['side']=='sell'))
            query = dict(type='1', after=result[-1]['a'])
        raise ValueError('trade page cap ' + coin)

    @checked
    def funding(self, coin, start, end):
        """Inclusive, realized rates only. Mark proxy is the settlement minute open."""
        symbol = self._contract(coin)['instId']
        require(0 <= end-start < 7*24*HOUR and end <= self.now(), 'funding interval')
        first = ((start+HOUR-1)//HOUR)*HOUR
        if first > end:
            return []
        live = self._get('public/funding-rate', instId=symbol)[0]
        due = int(live['fundingTime'])
        step = int(live['nextFundingTime']) - due
        require(live['instId'] == symbol and step in [h*HOUR for h in (1,2,4,6,8)]
                and due > end and due % HOUR == 0 and due <= self.now()+step+30_000,
                'funding schedule uncertain')
        rows = self._get('public/funding-rate-history', instId=symbol, limit=200)
        prior = due
        result = []
        for row in rows:
            t = int(row['fundingTime'])
            require(row['instId'] == symbol and prior-t == step, 'funding gap or cadence change')
            prior = t
            if t < start:
                break
            if t <= end:
                rate = float(row['realizedRate'])
                require(abs(rate) < 1, 'invalid funding rate')
                mark = self._get('market/history-mark-price-candles', instId=symbol,
                                 after=t+60_000, bar='1m', limit=1)[0]
                require(int(mark[0]) == t and mark[-1] == '1', 'missing funding mark')
                result.append(dict(fundingTime=t, fundingRate=rate, markPrice=number(mark[1])))
            if t-step < start:
                break
        require(prior-step < start, 'incomplete settlements')
        return result[::-1]
