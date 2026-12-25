"""Monthly archive collector for the frozen M15.70/71 forward test. No orders, no API keys.

Usage: python collect91.py FIRST_ENTRY LAST_MONTH OUT.json.gz
Only complete public months are used. Entries from 2027 on stay locked until config.json
says released, with a start day set by Christoph.
"""
import csv, gzip, io, json, re, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent
S3 = 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?'
BN = 'https://data.binance.vision/data/futures/um/'
OK = 'https://static.okx.com/cdn/okex/traderecords/candlesticks/monthly/'
DAY = timedelta(days=1)


def allowed(first, config=None):
    """Refuse any window that touches 2027 before the release."""
    c = config or json.loads((HERE / 'config.json').read_text())
    if first >= date(2027, 1, 1):
        if not c['released'] or not c['start'] or first < date.fromisoformat(c['start']):
            raise PermissionError('2027 is locked: release and start day are missing in config.json')
        return None
    return date(2026, 12, 1)            # exclusive end for rehearsals


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
        except OSError: pass
        time.sleep(1 + i)
    raise RuntimeError(url)


def unzip(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return list(csv.reader(z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()))


@lru_cache(4000)
def table(kind, coin, month, step=''):
    """Rows of one monthly Binance file, None when the file does not exist."""
    q = urllib.parse.quote(coin); mid = f'{step}/' if step else ''
    d = get(f'{BN}monthly/{kind}/{q}/{mid}{q}-{step or kind}-{month}.zip')
    return None if d is None else [r for r in unzip(d) if r and r[0].isdigit()]


def listing(prefix, tag):
    out, marker = [], ''
    while True:
        x = get(S3 + urllib.parse.urlencode(dict(delimiter='/', prefix=prefix, marker=marker))).decode()
        found = re.findall(f'<{tag}>([^<]+)</{tag}>', x)
        out += found
        if '<IsTruncated>true' not in x: return out
        marker = re.search('<NextMarker>([^<]+)', x)[1]


def months(a, b):
    out = []
    while (a.year, a.month) <= (b.year, b.month):
        out.append(f'{a:%Y-%m}'); a = (a.replace(day=1) + 32 * DAY).replace(day=1)
    return out


def first_month(coin):
    keys = [k for k in listing(f'data/futures/um/monthly/klines/{coin}/1d/', 'Key') if k.endswith('.zip')]
    return min(k[-11:-4] for k in keys) if keys else None


def okx_launch(coin, first, entry):
    """First archived OKX day (exchange date) before the entry, 'earlier', or None."""
    base = re.sub(r'^(1000000|1000)(?=[A-Z])', '', coin[:-4])
    inst = f'{base}-USDT-SWAP'
    for i, m in enumerate(months((first.replace(day=1) - DAY).replace(day=1), entry)):
        d = get(f'{OK}{m.replace("-", "")}/{urllib.parse.quote(inst)}-candlesticks-{m}.zip')
        if d is None: continue
        t = min(int(r[8]) for r in unzip(d)[1:] if r)
        launch = datetime.fromtimestamp(t / 1000, timezone.utc).date()
        return 'earlier' if i == 0 and launch <= date.fromisoformat(m + '-01') else str(launch)
    return None


def open_interest(coin, day):
    out = {}
    for i in range(-1, 5):
        d = day + i * DAY; q = urllib.parse.quote(coin)
        x = get(f'{BN}daily/metrics/{q}/{q}-metrics-{d}.zip')
        if x is None: continue
        rows = unzip(x); head = rows[0]; t, v = head.index('create_time'), head.index('sum_open_interest')
        out.update({r[t]: float(r[v]) for r in rows[1:] if r[t].endswith(':45:00') and r[v]})
    t0 = datetime(day.year, day.month, day.day)
    return [out.get(str(t0 + timedelta(hours=h, minutes=-15))) for h in range(120)]


def event(coin, first, age):
    """Everything the frozen rules need, plus the reason when an entry is blocked."""
    day = first + age * DAY
    base = int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp())
    daily = {}
    for m in months(first, day):
        for r in table('klines', coin, m, '1d') or []:
            daily[str(datetime.fromtimestamp(int(r[0]) / 1000, timezone.utc).date())] = [float(r[1]), float(r[7])]
    bars, marks, rates = [None] * 121, {}, []
    for m in months(day - DAY, day + 5 * DAY):
        for r in table('klines', coin, m, '1h') or []:
            h = (int(r[0]) // 1000 - base) // 3600
            if 0 <= h <= 120: bars[h] = [float(v) for v in r[1:5]]
        for r in table('markPriceKlines', coin, m, '1h') or []:
            marks[(int(r[0]) // 1000 - base) // 3600] = float(r[1])
        for r in table('fundingRate', coin, m) or []:
            h = round((int(r[0]) / 1000 - base) / 3600)
            if -24 <= h <= 120: rates.append([h, int(r[1]), float(r[2])])
    rates = [[h, n, v, marks.get(h)] for h, n, v in sorted(rates)]
    # Only data before the entry may enter the file from the daily series.
    daily = {d: v for d, v in daily.items() if d < str(day)}
    return dict(coin=coin, first=str(first), age=age, day=str(day), daily=daily, bars=bars, rates=rates,
                okx=okx_launch(coin, first, day), oi=open_interest(coin, day))


def main(first_entry, last_month, out):
    start = date.fromisoformat(first_entry); cut = allowed(start)
    end = (date.fromisoformat(last_month + '-01') + 32 * DAY).replace(day=1)       # exclusive
    if cut and end > cut: raise PermissionError('rehearsals end with November 2026')
    if table('fundingRate', 'BTCUSDT', last_month) is None: raise RuntimeError('month is not published yet')
    prefix = 'data/futures/um/monthly/klines/'
    coins = [p[len(prefix):-1] for p in listing(prefix, 'Prefix') if p.endswith('USDT/')]
    with ThreadPoolExecutor(24) as pool:
        born = dict(zip(coins, pool.map(first_month, coins)))
        lo = f'{start - 31 * DAY:%Y-%m}'
        fresh = sorted(c for c, m in born.items() if m and lo <= m <= last_month)
        def begin(c):
            return date.fromtimestamp(0) + int(table('klines', c, born[c], '1d')[0][0]) // 86400000 * DAY
        begins = dict(zip(fresh, pool.map(begin, fresh)))
        jobs = [(c, d, a) for c, d in begins.items() for a in (7, 30) if start <= d + a * DAY and d + (a + 5) * DAY < end]
        events = list(pool.map(lambda j: event(*j), jobs))
    events.sort(key=lambda e: (e['day'], e['coin']))
    with gzip.GzipFile(out, 'wb', mtime=0) as f:
        f.write(json.dumps(dict(first_entry=first_entry, last_month=last_month, events=events), separators=(',', ':'), ensure_ascii=False).encode())
    print(len(coins), 'contracts', len(fresh), 'new', len(events), 'events')


if __name__ == '__main__':
    main(*sys.argv[1:])
