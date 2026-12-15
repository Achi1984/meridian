#!/usr/bin/env python3
"""Generic Binance Vision USD-M archive collector (8h mark klines + funding), parameterised by env.

SYMBOLS=AAAUSDT,BBBUSDT START=2024-08 END=2026-12 (END exclusive, YYYY-MM) OUT=/tmp/x.json
A month missing in the official archive is recorded as missing, never filled in.
"""
import json, os, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = 'https://data.binance.vision/data/futures/um/monthly'


def load_lib():
    # Reuse the parsing helpers of the frozen V1 collector without running its main block.
    src = open(os.path.join(os.path.dirname(__file__), 'collect-cross-venue-binance.py')).read()
    head = src.split("payload={'source'")[0]
    ns = {}
    exec(compile(head, 'collect-cross-venue-binance.py', 'exec'), ns)
    return ns


def month_keys(start, end):
    y, m = map(int, start.split('-'))
    ey, em = map(int, end.split('-'))
    while (y, m) < (ey, em):
        yield f'{y:04d}-{m:02d}'
        m += 1
        if m == 13:
            y, m = y + 1, 1


def main():
    lib = load_lib()
    symbols = [s for s in os.environ['SYMBOLS'].split(',') if s]
    months = list(month_keys(os.environ['START'], os.environ['END']))
    out = {'source': 'Binance Vision official public archive', 'start': months[0], 'endExclusive': os.environ['END'], 'assets': {}}

    def fetch(symbol, ym):
        marks = funding = None
        try:
            marks = lib['parse_marks'](lib['fetch_zip'](f'{BASE}/markPriceKlines/{symbol}/8h/{symbol}-8h-{ym}.zip'))
        except urllib.error.HTTPError:
            pass
        try:
            funding = lib['parse_funding'](lib['fetch_zip'](f'{BASE}/fundingRate/{symbol}/{symbol}-fundingRate-{ym}.zip'))
        except urllib.error.HTTPError:
            pass
        return symbol, ym, marks, funding

    for symbol in symbols:
        marks, funding, missing = [], [], []
        with ThreadPoolExecutor(max_workers=8) as ex:
            for fut in as_completed([ex.submit(fetch, symbol, ym) for ym in months]):
                _, ym, mm, ff = fut.result()
                if mm is None or ff is None:
                    missing.append(ym)
                marks += mm or []
                funding += ff or []
        dm, df = lib['dedupe'](marks, 'time'), lib['dedupe'](funding, 'fundingTime')
        out['assets'][symbol[:-4]] = {'binanceMarks': dm, 'binanceFunding': df, 'missingMonths': sorted(missing),
                                      'coverage': {'marks': len(dm), 'funding': len(df)}}
        print(symbol, len(dm), len(df), 'missing', sorted(missing), flush=True)
    with open(os.environ['OUT'], 'w') as f:
        json.dump(out, f, separators=(',', ':'))


if __name__ == '__main__':
    main()
