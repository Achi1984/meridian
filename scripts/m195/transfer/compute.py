"""M19.46 independent market panels and matched account controls."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import zipfile

import numpy as np
from acquire import guard, okjobs, FIRST, MARK, STEP, END, P, SYMS
from rebuild import build

sys.path.insert(0, str(P/'m193'))
from experiment import simulate, summarize, signals, load_np, utc, save
from replay import validate

HERE = Path(__file__).parent
CONTROLS = ('ETH', 'ENA')
PIN = '5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
HOUR = 3600000


def clean_bar(row):
    t = int(row[0])
    o, h, l, c, v = map(float, row[1:6])
    if not (FIRST <= t < MARK and t % STEP == 0 and row[-1] == '1'
            and math.isfinite(o) and math.isfinite(c)
            and 0 < l <= min(o, c) <= max(o, c) <= h < math.inf
            and 0 <= v < math.inf):
        raise ValueError(('invalid bar', t))
    return dict(time=t, open=o, high=h, low=l, close=c, volume=v)


def funding_rows(p, s):
    with zipfile.ZipFile(p) as z:
        fn, = z.namelist()
        for x in csv.DictReader(io.StringIO(z.read(fn).decode())):
            t = int(x['funding_time'])
            k = t // HOUR * HOUR
            if k < FIRST:
                continue
            rate = float(x['funding_rate'])
            if (x['instrument_name'] != s + '-USDT-SWAP' or not math.isfinite(rate)
                    or t-k > 30000 or k >= END):
                raise ValueError(('rate', t))
            yield k, rate, t-k


def panel(root, archive, s):
    guard()
    if hashlib.sha256(archive.read_bytes()).hexdigest() != PIN:
        raise ValueError('artifact')
    with zipfile.ZipFile(archive) as z:
        old = json.loads(z.read('alt-results/' + s + '.json'))
    oldbars, r = validate(old, MARK)
    b = {x['time']: x for x in oldbars}
    overlap = adjusted = lag = 0
    seen = set()
    for p, _ in okjobs(root/'okx', s):
        guard()
        if p.suffix == '.zip':
            for k, rate, delay in funding_rows(p, s):
                adjusted += int(delay != 0)
                lag = max(lag, delay)
                if k in seen:
                    raise ValueError(('duplicate funding', s, k))
                seen.add(k)
                if k in r:
                    if k < MARK or r[k] != rate:
                        raise ValueError(('funding mismatch', s, k))
                    overlap += 1
                r[k] = rate
        else:
            for x in json.loads(p.read_bytes()):
                t = int(x[0])
                if t < FIRST:
                    continue
                if t in b or t >= MARK:
                    raise ValueError(('overlap', s, t))
                b[t] = clean_bar(x)
    if sorted(b) != list(range(FIRST, END, STEP)):
        raise ValueError((s, 'bars', len(b)))
    if sorted(r) != list(range(FIRST, END, 32*STEP)):
        raise ValueError((s, 'funding', len(r)))
    if overlap != 119:
        raise ValueError(('funding overlap', s, overlap))
    data = dict(bars=[b[t] for t in sorted(b)], rates={t: r[t] for t in sorted(r)})
    raw = json.dumps(data, allow_nan=False).encode()
    guard()
    (root/(s + '.json')).write_bytes(raw)
    return dict(market=s, bars=len(b), rates=len(r), aligned=adjusted,
                max_lag_ms=lag, matched=overlap, okx=hashlib.sha256(raw).hexdigest())


def controls(old, s):
    pins = json.loads((P/'m193'/'inputs.json').read_text())
    for file in (s + '.json', s + '_perp.npz', s + '_spot.npz'):
        guard()
        if hashlib.sha256((old/file).read_bytes()).hexdigest() != pins[file]:
            raise ValueError('control data')
    d = json.loads((old/(s + '.json')).read_bytes())
    return dict(market=s, bars=len(d['bars']), rates=len(d['rates']),
                aligned='', max_lag_ms='', matched='', okx=pins[s + '.json'],
                spot=pins[s + '_spot.npz'], perp=pins[s + '_perp.npz'])


def accepted(spot, perp, i):
    if i < 1:
        raise ValueError("previous candle required")
    k = i - 1
    return (spot['volume'][k] > 0 and perp['volume'][k] > 0
            and spot['buy'][k] <= 0.5*spot['volume'][k]
            and perp['buy'][k] > 0.5*perp['volume'][k])


def check_control(s, rule, c, out):
    with (P/'m193'/'runs.csv').open() as tmp:
        chk = next(x for x in csv.DictReader(tmp)
                   if x['rule'] == rule and x['coins'] == s and int(x['bps']) == c)
    for col in ('n', 'net', 'dd', 'no3', 'no5w'):
        if float(chk[col]) != out[col]:
            raise ValueError(('control replication', s, col))


def run(root, old, archive, s):
    guard()
    if s in CONTROLS:
        meta = controls(old, s)
        folder = old
    else:
        meta = panel(root, archive, s)
        for k in ('spot', 'perp'):
            meta[k] = build(root, s, k)['sha256']
        folder = root
    guard()
    d = json.loads((folder/(s + '.json')).read_bytes())
    b = d['bars']
    r = {int(k): v for k, v in d['rates'].items()}
    off = (b[0]['time'] - FIRST) // STEP
    spot, perp = (load_np(folder, s, v) for v in ('spot', 'perp'))
    if not np.array_equal(spot['time'], [x['time'] for x in b]):
        raise ValueError('mismatched timeline')
    f = {i+off: dict(base=True, perp_only=accepted(spot, perp, i))
         for i in signals(b, [x['volume'] for x in b])}
    rows, years = [], []
    for rule in ('base', 'perp_only'):
        for c in (7, 14):
            out, closed = simulate({s: (b, r, off, f)}, rule, c)
            out['signals'] = sum(int(flags[rule]) for flags in f.values())
            out['blocked'] = out['signals'] - out['n'] - out['pending'] - out['denied']
            rows.append(out)
            if s in CONTROLS:
                check_control(s, rule, c, out)
            for y in range(2025 if s == 'ENA' else 2024, 2027):
                part = [t for t in closed if utc(y) <= t['entry'] < utc(y+1)]
                years.append(dict(market=s, rule=rule, bps=c, year=y, **summarize(part)))
    return meta, rows, years


def export(results, folder):
    guard()
    meta, rows, years = [], [], []
    for d, r, y in results:
        meta.append(d)
        rows += r
        years += y
    if (HERE/'panels.csv').exists():
        with (HERE/'panels.csv').open() as f:
            if list(csv.DictReader(f)) != [{k: str(v) for k, v in m.items()} for m in meta]:
                raise ValueError('panel drift')
    folder.mkdir(parents=True, exist_ok=True)
    save(folder/'panels.csv', meta)
    save(folder/'outcomes.csv', rows)
    save(folder/'annual.csv', years)


if __name__ == '__main__':
    root, old, archive, dest = map(Path, sys.argv[1:5])
    results = []
    for s in (*SYMS, *CONTROLS):
        result = run(root, old, archive, s)
        results.append(result)
        print(s, result[0], flush=True)
    export(results, dest)
