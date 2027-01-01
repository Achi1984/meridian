"""WT166–170. SOL top-of-book coverage only. No signal or fill changes."""
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
import gzip
from http.client import HTTPException
from io import TextIOWrapper
from math import isfinite
import sys
import time
from urllib.request import Request, urlopen

MAX_AGE = 1_000_000
BASE = 'https://datasets.tardis.dev/v1/binance-futures/quotes'


def _positive(value):
    if not value:
        return None
    x = float(value)
    return x if isfinite(x) and x > 0 else None


def _select(rows, targets):
    """Both clocks must be fresh. Age is the older clock's age in µs."""
    h = next(rows)
    ex, sym, clock, recv, bid, ask, bs, az = map(h.index, (
        'exchange', 'symbol', 'timestamp', 'local_timestamp',
        'bid_price', 'ask_price', 'bid_amount', 'ask_amount'))
    points = sorted(set(targets))
    best = {}
    for row in rows:
        exchange, local = int(row[clock]), int(row[recv])
        available = max(exchange, local)
        j = bisect_left(points, available)
        if j == len(points) or points[j] > available + MAX_AGE:
            continue
        if row[ex] != 'binance-futures' or row[sym] != 'SOLUSDT':
            raise ValueError('unexpected market')
        rank = (available, local)
        while j < len(points) and points[j] <= available + MAX_AGE:
            target = points[j]
            j += 1
            if target in best and rank < best[target][0]:
                continue
            age = target - min(exchange, local)
            values = [None] * 5
            if age <= MAX_AGE:
                b, a = _positive(row[bid]), _positive(row[ask])
                if b and a and b < a:
                    values = [age, b, a, _positive(row[bs]), _positive(row[az])]
            # A broken later snapshot invalidates an earlier valid one.
            best[target] = (rank, values)
    return {t: v for t, (_, v) in best.items()}


def _day(task):
    day, targets = task
    if day.day != 1:
        return {}
    url = f'{BASE}/{day:%Y/%m/%d}/SOLUSDT.csv.gz'
    for attempt in range(3):
        try:
            req = Request(url, headers={'User-Agent': 'Meridian-Archive/1.0'})
            with urlopen(req, timeout=60) as resp, gzip.GzipFile(fileobj=resp) as gz:
                with TextIOWrapper(gz, encoding='utf-8-sig', newline='') as stream:
                    return _select(csv.reader(stream), targets)
        except (OSError, HTTPException, EOFError) as err:
            if attempt < 2 and getattr(err, 'code', None) not in (401, 403, 404):
                time.sleep(2**attempt)
                continue
            print('BOOK180', url, err, file=sys.stderr)
            return {}
        except (ValueError, StopIteration, IndexError, csv.Error) as err:
            print('BOOK180', url, repr(err), file=sys.stderr)
            return {}


def check(entries):
    """Preserve input order and duplicate targets. Never fetch day two."""
    entries = list(entries)
    plan = {}
    for ms, d, qty in entries:
        day = datetime.fromtimestamp(ms // 1000, timezone.utc).date()
        if day.day == 1:
            plan.setdefault(day, set()).add(ms * 1000)
    quotes = {}
    with ThreadPoolExecutor(4) as pool:
        for result in pool.map(_day, plan.items()):
            quotes.update(result)
    return [[ms, d, qty, *quotes.get(ms * 1000, [None] * 5)] for ms, d, qty in entries]
