"""Offline-only reconstruction of long ALGO M19.153 from the pinned cut archive.

Specification: early170, transfer120, cadence, exits140, protect140,
features150, study155, study165 and study195 at 76be224287752ed6dc916646055039dbab9f281a.
No project imports, exogenous signal lists or strategy selection.
"""
from pathlib import Path
from statistics import median
import csv
import hashlib
from datetime import datetime, timezone
from math import fsum, hypot, log, isfinite
import io
import json
import zipfile

import numpy as np

M = 60_000
Q = 15*M
DAY = 96*Q
BEGIN = 1_640_995_200_000
MID = 1_704_067_200_000
STOP = 1_796_083_200_000


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


class _Cut:
    PIN = '38dfe7e84ad26a89ca4585f2bc28629bb194815fd88d1cba71cc16953bf67690'

    def __init__(self, path):
        self.base = Path(path).resolve()
        manifest = self.read('archive_manifest.json', self.PIN)
        meta = json.loads(manifest)
        require(meta['cutoff_exclusive_ms'] == STOP, 'wrong cutoff')
        self.pins = {f['source']:f['extract_sha256'] for f in meta['files']}

    def read(self, name, pin=None):
        target = self.base/name
        expected = pin if pin else self.pins[name]
        require(not target.is_symlink() and self.base in target.resolve().parents, 'path')
        raw = target.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected, 'archive hash')
        return raw

    def stream(self, name):
        return io.BytesIO(self.read(name))


def arrays(path, start, end, step, fields):
    with np.load(path, allow_pickle=False) as table:
        require(np.array_equal(table['time'], np.arange(start, end, step)), 'array grid')
        return tuple(table[field] for field in fields)


def candidates(root, bars, start, end):
    """Derive signal boundaries directly from the three aligned 15m archives."""
    first = bars[0]['time']
    require([b['time'] for b in bars] == list(range(first, STOP, Q)), 'ALGO grid')
    def pressure(venue):
        return arrays(root.stream(f'm194/ALGO_{venue}.npz'), first, STOP, Q, ('buy','volume'))
    sb, sv = pressure('spot')
    fb, fv = pressure('perp')
    volumes = [b['volume'] for b in bars]
    found = []
    for j in range((start-first)//Q - 1, (end-first)//Q - 1):
        p = bars[j]
        if (sv[j] > 0 and fv[j] > 0 and sb[j] <= sv[j]/2 and fb[j] > fv[j]/2
                and p['close'] < p['open'] and p['high'] >= 1.02*bars[j-3]['open']
                and p['close'] <= .995*p['high']
                and volumes[j] >= 1.5*median(volumes[j-96:j])):
            found.append(p['time']+Q)
    return found


def records(path):
    with zipfile.ZipFile(path) as archive:
        name, = archive.namelist()
        with archive.open(name) as stream:
            yield from csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig'))


def benchmark(root, coin, early):
    """Previous 28 daily log returns and confirmation using 15m closes."""
    if early:
        samples = {}
        for path in root.pins:
            if path.endswith('.zip') and f'{coin}USDT-15m-' in path:
                for r in records(root.stream(path)):
                    t = int(r['open_time'])
                    require(BEGIN <= t < MID and t not in samples and t%Q == 0, 'benchmark')
                    samples[t] = float(r['open']), float(r['close'])
        require(len(samples) == (MID-BEGIN)//Q, 'incomplete benchmark')
        opens, closes = zip(*(samples[t] for t in range(BEGIN, MID, Q)))
        start = BEGIN
    else:
        start = MID
        opens, closes = arrays(root.stream(f'm193/{coin}_perp.npz'), MID, STOP, Q, ('open','close'))
    daily = {start+d*DAY: log(c/o) for d,(o,c) in enumerate(zip(opens[::96], closes[95::96]))}
    return daily, lambda t: closes[(t-start)//Q-1]


def interest(root, signals):
    needed = {t+k*M for t in signals for k in (-5,25,55,85,115,145,175,235)}
    values = {}
    for date in {datetime.fromtimestamp(t/1000,timezone.utc).date() for t in needed}:
        for r in records(root.stream(f'm194ctx/metrics-{date}.zip')):
            t = int(datetime.fromisoformat(r['create_time']).replace(tzinfo=timezone.utc).timestamp()*1000)
            if t in needed:
                require(t not in values and r['symbol']=='ALGOUSDT', 'OI identity')
                values[t] = float(r['sum_open_interest'])
    require(set(values)==needed and all(isfinite(x) and x>0 for x in values.values()), 'OI gaps')
    return values


def adaptive(t, bars, price, oi):
    """At four hours, rising OI is required to extend the base holding time."""
    if (bars[239]['close'] <= max(price,bars[209]['close'])
            or oi[t+235*M] <= oi[t-5*M]):
        return 240
    for k in (300,360,420):
        last = bars[k-1]['close']
        if last < price or last <= bars[k-31]['close']:
            return k
    return 480


def leg(t, k, bars, signals, rates):
    lag = 5 if t+k*M in signals else 1
    j = next((i for i in range(k+lag,k+7) if bars[i]['volume']>0), None)
    require(j is not None, 'no executable minute')
    funding = fsum(b['open']*rates[b['time']] for b in bars[6:j+1] if b['time']%(480*M)==0)
    return t+j*M, bars[j]['open'], funding


def algo(root: Path, early: bool):
    """Return long entries, final closes and optional half closes. Cost sign is positive."""
    root = _Cut(root)
    require(type(early) is bool, 'period')
    start, end = (BEGIN,MID) if early else (MID,STOP)
    source = json.loads(root.read('m194/ALGO_bars.json'))
    signals = candidates(root, source['bars'], start+28*DAY, end)
    rates = {int(t): value for t,value in source['rates'].items()}
    require(all(t<STOP for t in rates), 'late funding')
    oi = interest(root, signals)
    refs = [benchmark(root, sym, early) for sym in ('BTC','ETH')]
    step = M if early else Q
    epoch = source['bars'][0]['time'] if early else MID
    name = 'm194/ALGO_perp_1m.npz' if early else 'm193/ALGO_perp.npz'
    close, buy, volume = arrays(root.stream(name),epoch,STOP,step,('close','buy','volume'))

    def strong(at):
        last = (at-epoch)//step
        first = last-30*M//step
        require(fsum(volume[first:last])>0, 'pressure gap')
        return (close[last-1] > close[first-1]
                and fsum(buy[first:last]) > 0.5*fsum(volume[first:last]))

    out = []
    for t in signals:
        bars = json.loads(root.read(f'm195/paths/{t}.json'))
        require([b['time'] for b in bars]==list(range(t,t+721*M,M)) and
                t+720*M<STOP and bars[5]['volume']>0, 'path grid')
        price = bars[5]['open']
        first = t//DAY*DAY-28*DAY
        moves = [fsum(d[x] for d,_ in refs)/2 for x in range(first,first+28*DAY,DAY)]
        norm = hypot(*moves)
        phase = fsum(moves)/norm if norm else 0
        hold = adaptive(t,bars,price,oi)
        partial = None
        if phase<=-1:
            for k in (60,120,180):
                at = t+k*M
                if (bars[k-1]['close']>price and oi[at-5*M]<oi[at-35*M]
                    and fsum(b['volume'] for b in bars[k-30:k])
                        < fsum(b['volume'] for b in bars[k-60:k-30])):
                    if not strong(at):
                        hold = k
                    break
        elif (phase>=1 and bars[119]['close']>price
              and all(get(t+120*M)>get(t) for _,get in refs)):
            partial = leg(t,120,bars,signals,rates)
        final = leg(t,hold,bars,signals,rates)
        require(t+5*M < final[0] < end, 'exit after cutoff')
        out.append((t+5*M,price,final,partial))
    return out
