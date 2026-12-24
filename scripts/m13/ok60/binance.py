"""M13.58. Descriptive symbol pairs, own D7, 120h SHORT without stop.

Only pre-funding P&L per 100 after 10 bp per side is comparable here.
Net values are from #2329. A blank is unknown, never zero.
"""
import csv
import hashlib
import math
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
END = date(2026, 12, 1)
DAY = timedelta(days=1)
EVENT_HASH = '5c1a8b49b70f71f014799a6bea9c7f65f285762ae90393dbec16f37b91a9500c'


def checked(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f'Input checksum mismatch: {path}')
    return path


def rows(path):
    with Path(path).open(newline='') as f:
        yield from csv.DictReader(f)


def valid_day(value):
    day = date.fromisoformat(value)
    if day < date(2021, 12, 1) or day + 5*DAY >= END:
        raise ValueError('Outside frozen window')
    return day


def number(value):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError('Nonfinite input')
    return x


def prices(symbols):
    daily = {symbol: {} for symbol in symbols}
    for i, line in enumerate((ROOT/'risk/files.sha256').read_text().splitlines()[:8]):
        digest, name = line.split()
        if name != f'days{i}.csv':
            raise ValueError(name)
        with checked(ROOT/name, digest).open() as f:
            for coin, day, op, _, vol in csv.reader(f):
                if coin not in daily or day == 'missing' or day >= str(END):
                    continue
                d = date.fromisoformat(day)
                if d in daily[coin] or number(op) <= 0 or number(vol) <= 0:
                    raise ValueError((coin, day))
                daily[coin][d] = float(op)
    return daily


def build():
    events = {}
    for r in rows(checked(ROOT/'events2329.csv', EVENT_HASH)):
        if r['age'] == '7':
            if r['coin'] in events:
                raise ValueError('Duplicate Binance D7')
            events[r['coin']] = r
    candidates = [r for r in rows(HERE/'candidates.csv') if r['status'] in ('flat', 'directional')]
    symbols = [r['inst'].removesuffix('-USDT-SWAP')+'USDT' for r in candidates]
    if len(set(symbols)) != len(symbols) or len(symbols) != 260:
        raise ValueError('Unexpected frozen universe')
    daily = prices(set(symbols) | {'BTCUSDT'})
    btc = daily['BTCUSDT']
    for cand, coin in zip(candidates, symbols):
        r = events[coin]
        d = valid_day(r['day'])
        a = daily[coin]
        if (cand['binance_day'] != r['day'] or min(a) != d-7*DAY
                or not all(d+i*DAY in a for i in range(-7, 6))):
            raise ValueError(f'{coin} date or price coverage')
        ratio = a[d+5*DAY] / a[d]
        cost = .1*(1+ratio)
        short = 100*(1-ratio)-cost
        long = 100*(ratio-1)-cost
        move = 100*(btc[d-DAY]/btc[d-31*DAY]-1)
        phase = 'flat' if abs(move) <= 5 else ('up' if move > 5 else 'down')
        expected = dict(shortRaw=short, longRaw=long, btc=move, cost=cost)
        if r['paid']:
            paid = number(r['paid'])
            expected.update(short=short+paid, long=long-paid)
        elif r['short'] or r['long']:
            raise ValueError(f'{coin} missing funding')
        if phase != r['phase'] or any(abs(number(r[k])-v) > 1.1e-6 for k,v in expected.items()):
            raise ValueError(f'{coin} inconsistent with #2329')
        yield dict(inst=cand['inst'], coin=coin, day=r['day'], phase=phase, btc=move,
                   hold_before_funding=short, paid=r['paid'], long_net=r['long'], short_net=r['short'])


def paired(events=HERE/'events.csv', reference=HERE/'binance.csv'):
    """Eligible OKX rows are expected to be BTC-flat. Validate on actual date."""
    ref = {}
    for r in rows(reference):
        if r['inst'] in ref:
            raise ValueError('Duplicate reference')
        ref[r['inst']] = r
    btc = prices({'BTCUSDT'})['BTCUSDT']
    out, seen = [], set()
    for r in rows(events):
        inst = r['inst']
        if inst in seen or r['eligible'] not in ('0','1'):
            raise ValueError(inst)
        seen.add(inst)
        if r['eligible'] == '0':
            continue
        b = ref[inst]
        d, db = valid_day(r['day']), valid_day(b['day'])
        if abs(100*(btc[d-DAY]/btc[d-31*DAY]-1)) > 5:
            raise ValueError(f'{inst} OKX not flat')
        x, y = number(r['hold_before_funding']), number(b['hold_before_funding'])
        out.append(dict(inst=inst, day=r['day'], binance_day=b['day'], lag_days=(d-db).days,
                        binance_phase=b['phase'], okx=x, binance=y, delta=x-y))
    return out


def compare(events=HERE/'events.csv', reference=HERE/'binance.csv'):
    pairs = paired(events, reference)
    groups = dict(all=pairs, both_flat=[r for r in pairs if r['binance_phase']=='flat'],
                  same_day=[r for r in pairs if r['lag_days']==0])
    return {key: dict(n=len(group), **{k: mean(r[k] for r in group) if group else None
                                       for k in ('okx','binance','delta')})
            for key, group in groups.items()}


if __name__ == '__main__':
    data = list(build())
    with (HERE/'binance.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=data[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
