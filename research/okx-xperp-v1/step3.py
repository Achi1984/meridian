"""Schritt 3: einmalige Auswertung der eingefrorenen Trendregel. Keine Orders, keine Parameter."""
import csv
import datetime as dt
import hashlib
import io
import json
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

BASE = 'https://data.binance.vision/data/'
DAY, BAR = 86_400_000, 300_000
START, END = dt.date(2026, 11, 21), dt.date(2027, 1, 1)   # Ende exklusiv
LEVERAGE, SUBACCOUNT = .5, 500.


def ms(day):
    return (day - dt.date(1970, 1, 1)).days * DAY


def signal(closes):
    """60 abgeschlossene Tagesschlüsse, ältester zuerst."""
    if len(closes) != 60 or any(c is None for c in closes):
        return 0
    now, old = sum(closes[10:]) / 50, sum(closes[:50]) / 50
    last = closes[-1]
    return 1 if last > now > old else -1 if last < now < old else 0


def simulate(spot, bars, rates, start, end, cost):
    """Ein Teilkonto. bars: {ms: (open, high, low, close)}, rates: {ms: funding}."""
    cash, qty, entry, side = SUBACCOUNT, 0., 0., 0
    fees = paid = 0.
    trades, path, before = [], [], cash
    for t in range(start, end, BAR):
        o, h, l, c = bars[t]
        if t in rates and qty:
            charge = qty * o * rates[t]
            cash -= charge
            paid += charge
        if t % DAY == 2 * BAR:
            day = t // DAY * DAY
            target = signal([spot.get(day - (60 - i) * DAY) for i in range(60)])
            if target != side:
                if qty:
                    fee = abs(qty) * o * cost
                    cash += qty * (o - entry) - fee
                    fees += fee
                    trades[-1].update(exitAt=t, exit=o, net=cash - before)
                    qty = 0.
                if target:
                    before = cash
                    qty, entry = target * LEVERAGE * cash / o, o
                    fee = abs(qty) * o * cost
                    cash -= fee
                    fees += fee
                    trades.append(dict(side=target, entryAt=t, entry=o))
                side = target
        worst, best = (l, h) if qty >= 0 else (h, l)
        path.append((cash + qty * (worst - entry), cash + qty * (best - entry)))
    if qty:
        fee = abs(qty) * c * cost
        cash += qty * (c - entry) - fee
        fees += fee
        trades[-1].update(openAtEnd=True, mark=c, net=cash - before)
    path.append((cash, cash))           # Endstand nach Ausstiegskosten
    return dict(final=cash, fees=fees, funding=paid, trades=trades, path=path)


def drawdown(path, begin):
    peak, worst = begin, 0.
    for low, high in path:
        peak = max(peak, high)          # vorsichtig: Hoch vor Tief derselben Kerze
        worst = max(worst, 1 - low / peak)
    return worst


def fetch(name):
    raw = urllib.request.urlopen(BASE + name, timeout=60).read()
    want = urllib.request.urlopen(BASE + name + '.CHECKSUM', timeout=60).read().split()[0].decode()
    got = hashlib.sha256(raw).hexdigest()
    if got != want:
        raise ValueError('Prüfsumme ' + name)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows = list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
    return name, got, [r for r in rows if r and r[0].isdigit()]


def stamp(value):
    value = int(value)
    return value // 1000 if value > 10**14 else value


def load(symbol):
    days = [START + dt.timedelta(i) for i in range((END - START).days)]
    spot = [f'spot/monthly/klines/{symbol}/1d/{symbol}-1d-2026-{m}.zip' for m in ('09', '10', '11')]
    spot += [f'spot/daily/klines/{symbol}/1d/{symbol}-1d-{d}.zip' for d in days if d.month == 12]
    perp = [f'futures/um/daily/klines/{symbol}/5m/{symbol}-5m-{d}.zip' for d in days]
    fund = [f'futures/um/monthly/fundingRate/{symbol}/{symbol}-fundingRate-2026-{m}.zip' for m in ('11', '12')]
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(fetch, spot + perp + fund))
    a, b = len(spot), len(spot) + len(perp)
    closes = {stamp(r[0]): float(r[4]) for f in got[:a] for r in f[2]}
    bars = {stamp(r[0]): tuple(map(float, r[1:5])) for f in got[a:b] for r in f[2]}
    rates = {round(int(r[0]) / 60000) * 60000: float(r[2]) for f in got[b:] for r in f[2]}
    begin, end = ms(START), ms(END)
    if any(t not in bars for t in range(begin, end, BAR)):
        raise ValueError('Lücke in Minutenkerzen ' + symbol)
    if any(t not in closes for t in range(begin - 60 * DAY, end - DAY, DAY)):
        raise ValueError('Lücke in Tageskerzen ' + symbol)
    if any(t not in rates for t in range(begin, end, 8 * 3_600_000)):
        raise ValueError('Lücke im Funding ' + symbol)
    return closes, bars, rates, {n: h for n, h, _ in got}


def main(out):
    begin, end = ms(START), ms(END)
    data = {s: load(s) for s in ('BTCUSDT', 'ETHUSDT')}
    report = dict(start=str(START), endExclusive=str(END), leverage=LEVERAGE, cases={}, files={})
    for case, cost in (('basis', .0016), ('stress', .0032)):
        runs = {s: simulate(d[0], d[1], d[2], begin, end, cost) for s, d in data.items()}
        total = [(sum(x[0] for x in p), sum(x[1] for x in p)) for p in zip(*(r['path'] for r in runs.values()))]
        report['cases'][case] = dict(
            net=sum(r['final'] for r in runs.values()) - 2 * SUBACCOUNT,
            maxDrawdown=drawdown(total, 2 * SUBACCOUNT),
            coins={s: dict(net=r['final'] - SUBACCOUNT, fees=r['fees'], funding=r['funding'],
                           maxDrawdown=drawdown(r['path'], SUBACCOUNT), trades=r['trades'])
                   for s, r in runs.items()})
    report['signals'] = {s: {str(START + dt.timedelta(i)): signal(
        [d[0].get(begin + (i - 60 + k) * DAY) for k in range(60)]) for i in range((END - START).days)}
        for s, d in data.items()}
    report['hold'] = {s: d[1][end - BAR][3] / d[1][begin + 2 * BAR][0] - 1 for s, d in data.items()}
    for d in data.values():
        report['files'].update(d[3])
    with open(out, 'w') as f:
        json.dump(report, f, indent=1, sort_keys=True)


if __name__ == '__main__':
    main(sys.argv[1])
