"""M17.08/09. Read public OKX candles only. No account, orders or private keys."""
import csv
import hashlib
import io
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

from hunter import MARKETS, RULES, triggers, stamp
from factory import definition
from mood import detect
from verify_live import verify

H = 3600000
END = 1798758000000  # 2026-12-31 23:00 UTC, midnight Vienna
URL = 'https://www.okx.com/api/v5/market/candles'
TRIALS = Path(__file__).parent/'research2531/trials.csv'


def now_ms():
    n = int(datetime.now(timezone.utc).timestamp()*1000)
    if n >= END:
        raise ValueError('reserved year')
    return n


def fetch(pair):
    symbol, hours = pair
    if symbol not in MARKETS or hours not in (1, 4):
        raise ValueError('source')
    now_ms()
    url = f'{URL}?instId={symbol}&bar={hours}H&limit=100'
    response = subprocess.run(['curl','-q','--fail','--silent','--max-time','15',
                               '--max-filesize','200000','--retry','1',url],
                              capture_output=True, timeout=36, check=True)
    now_ms()
    return json.loads(response.stdout)


def closed(payload, hours, now):
    if now >= END or payload.get('code') != '0' or hours not in (1,4):
        raise ValueError('time or exchange status')
    step = hours*H
    expected = now//step*step
    bars = []
    for row in reversed(payload['data']):
        if len(row) != 9 or row[8] not in ('0','1'):
            raise ValueError('schema')
        t = int(row[0])
        if t % step or t >= END or t > now:
            raise ValueError('misaligned timestamp')
        if row[8] == '0':
            if t != expected:
                raise ValueError('unconfirmed past candle')
            continue
        if t + step > now or (bars and bars[-1]['openTime']+step != t):
            raise ValueError('gap or future close')
        o,h,l,c,v = map(float, [*row[1:5],row[7]])
        if not all(math.isfinite(x) and x>0 for x in (o,h,l,c,v)) or not l<=min(o,c)<=max(o,c)<=h:
            raise ValueError('price or quote volume')
        bars.append(dict(openTime=t,open=o,high=h,low=l,close=c,quoteVolume=v))
    if len(bars) < (48 if hours==4 else 52) or bars[-1]['openTime']+step != expected:
        raise ValueError('insufficient or stale data')
    return bars


def catalog():
    raw = TRIALS.read_bytes()
    if hashlib.sha256(raw).hexdigest() != 'aeb3284017c2889eefa0729ff313dd81bff1c1630b6f669db977a809c482ae58':
        raise ValueError('trial drift')
    index = {(r['market'],r['rule']):r for r in csv.DictReader(io.StringIO(raw.decode()))}
    for market in MARKETS:
        for rule in RULES:
            row = index[market,rule]
            if definition(market, row['partner'], rule)['id'] != row['id']:
                raise ValueError('factory definition changed')
    return index


def report(payloads, now):
    trials = catalog()
    markets = {s:{h:closed(payloads[s,h],h,now) for h in (1,4)} for s in MARKETS}
    result = dict(asof=stamp(now).isoformat(), source=URL, mode='observation_only',
                  bars_1h_end=stamp(now//H*H).isoformat(),
                  bars_4h_end=stamp(now//(4*H)*4*H).isoformat(),
                  markets={}, observations=[], winners=[], orders_enabled=False)
    for symbol in MARKETS:
        other = next(s for s in MARKETS if s != symbol)
        one, four = markets[symbol][1], markets[symbol][4]
        phases = detect([dict(time=stamp(r['openTime']+H).isoformat(), close=r['close']) for r in one])
        last = phases[-1]
        result['markets'][symbol] = dict(close=last['close'], phase=last['phase'], raw=last['raw'],
            trend_24h=last['trend'], volatility=last['volatility'],
            changes=[r['time']+' '+r['phase'] for r in phases[-24:] if r['changed']],
            last_4h_volume_ratio=four[-1]['quoteVolume']/median(r['quoteVolume'] for r in four[-43:-1]))
        for back in reversed(range(6)):
            stop = four[-1-back]['openTime']+4*H
            frame = {s:{h:[r for r in rows if r['openTime']+h*H<=stop]
                        for h,rows in data.items()} for s,data in markets.items()}
            a,b = frame[symbol][4],frame[other][4]
            signals = triggers(a,b,len(a)-1)
            verify(symbol,frame,signals)
            for name in sorted(signals):
                trial = trials[symbol,name]
                spec = definition(symbol,other,name)
                result['observations'].append(dict(version=spec['version'],id=spec['id'],
                    condition=spec['condition'],signal=stamp(stop).isoformat(),
                    current=back==0, historical_status=trial['verdict'], rule=name))
    return result


def collect():
    before = now_ms()
    keys = [(s,h) for s in MARKETS for h in (1,4)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        payloads = dict(zip(keys,pool.map(fetch,keys),strict=True))
    after = now_ms()
    if before//H != after//H:
        raise ValueError('hour changed')
    return report(payloads, after)


if __name__ == '__main__':
    try:
        print(json.dumps(collect(), indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, IndexError, OSError, OverflowError, subprocess.SubprocessError) as exc:
        print('M17 BLOCKED: '+(str(exc) if isinstance(exc,ValueError) else type(exc).__name__),file=sys.stderr)
        sys.exit(2)
