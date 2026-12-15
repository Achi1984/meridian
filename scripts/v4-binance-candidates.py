#!/usr/bin/env python3
"""V4 universe step 1: rank Binance USD-M USDT perpetuals that also trade on Hyperliquid
by 2024-08 quote volume. Uses only archives up to 2024-08 (no look-ahead).

IN: HL_COINS (json list of Hyperliquid coin names), EXCLUDED (comma list)
OUT: RANKED (json)
Exact name match only: COIN on Hyperliquid <-> COINUSDT on Binance. Rescaled contracts
(Hyperliquid k-prefix, Binance 1000-prefix) are not matched; this is fixed before any PnL.
"""
import csv, io, json, os, re, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor

S3 = 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision'
PREFIX = 'data/futures/um/monthly/klines/'
MONTH = '2024-08'


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'MERIDIAN-V4-UNIVERSE/1'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def list_symbols():
    out, marker = [], ''
    while True:
        xml = get(f'{S3}?delimiter=/&prefix={PREFIX}&marker={marker}').decode()
        found = re.findall(r'<Prefix>' + re.escape(PREFIX) + r'([^/<]+)/</Prefix>', xml)
        out += found
        if '<IsTruncated>true</IsTruncated>' not in xml or not found:
            return sorted(set(out))
        marker = PREFIX + found[-1] + '/'


def quote_volume(symbol):
    # Daily klines summed over the month (the archive has no '1M' interval folder).
    url = f'https://data.binance.vision/{PREFIX}{symbol}/1d/{symbol}-1d-{MONTH}.zip'
    try:
        with zipfile.ZipFile(io.BytesIO(get(url))) as z:
            rows = [r for r in csv.reader(z.read(z.namelist()[0]).decode().splitlines()) if r]
    except Exception:
        return None
    total, days = 0.0, 0
    for r in rows:
        try:
            total += float(r[7])  # quote asset volume
            days += 1
        except (ValueError, IndexError):
            continue  # header row
    return total if days >= 28 else None


def main():
    hl = set(json.load(open(os.environ['HL_COINS'])))
    excluded = set(os.environ['EXCLUDED'].split(','))
    symbols = list_symbols()
    candidates = sorted(c for c in hl if f'{c}USDT' in symbols and c not in excluded)
    with ThreadPoolExecutor(max_workers=8) as ex:
        vols = dict(zip(candidates, ex.map(lambda c: quote_volume(f'{c}USDT'), candidates)))
    ranked = sorted(((c, v) for c, v in vols.items() if v), key=lambda x: -x[1])
    result = {'month': MONTH, 'binanceSymbolsListed': len(symbols), 'hyperliquidCoins': len(hl),
              'candidates': len(candidates), 'noAugustVolume': sorted(c for c, v in vols.items() if not v),
              'ranked': [{'rank': i + 1, 'coin': c, 'quoteVolume2024_08': v} for i, (c, v) in enumerate(ranked)]}
    json.dump(result, open(os.environ['RANKED'], 'w'), indent=1)
    print(json.dumps({k: result[k] for k in ('binanceSymbolsListed', 'hyperliquidCoins', 'candidates')}),
          [r['coin'] for r in result['ranked'][:25]])


if __name__ == '__main__':
    main()
