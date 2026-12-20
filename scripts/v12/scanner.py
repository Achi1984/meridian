"""Read-only V12 shadow scan. Results never backfill V11 signals or prices."""
import json
import math
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

STEP = 300_000
HOUR = 12 * STEP
CAP = 48
API = 'https://eea.okx.com/api/v5/'


def _ms(value):
    try:
        dt = datetime.fromisoformat(value)
        return int(dt.timestamp() * 1000) if dt.tzinfo else -1
    except (ValueError, TypeError, OverflowError):
        return -1


def _get(path, **params):
    with urlopen(Request(API + path + "?" + urlencode(params), headers={"User-Agent":"Meridian-discovery/1","Accept":"application/json"}), timeout=8) as response:
        payload = json.loads(response.read(4_000_000))
    if payload.get('code') != '0' or not isinstance(payload.get('data'), list):
        raise ValueError('provider')
    return payload['data']


def _observe(asset, end):
    symbol = asset['intervals']['market']['symbol']
    rows = _get('market/history-candles', instId=symbol, bar='5m', limit=16, after=end)
    bars = {}
    for row in rows:
        if len(row) < 9 or row[8] != '1':
            continue
        t = int(row[0])
        if not end - HOUR <= t < end:
            continue
        o, h, low, c, volume = (float(row[i]) for i in (1, 2, 3, 4, 7))
        if (t in bars or t % STEP or not all(math.isfinite(x) for x in (o,h,low,c,volume))
                or not (0 < low <= min(o, c) <= max(o, c) <= h) or volume < 0):
            raise ValueError('malformed')
        bars[t] = [t, o, h, low, c, volume]
    if len(bars) != 12:
        raise ValueError('gap')
    ordered = [bars[t] for t in sorted(bars)]
    end15 = end // (3 * STEP) * (3 * STEP)
    span = [bars[t] for t in range(end15 - 3 * STEP, end15, STEP)]
    volume = math.fsum(b[5] for b in span)
    return dict(symbol=symbol, rank=asset['rank'], bars5m=ordered,
                last15m=[span[0][0], span[0][1], max(b[2] for b in span),
                         min(b[3] for b in span), span[-1][4], volume])


def scan(discovery, now_ms):
    """Use one cutoff across symbols. Bar arrays = UTC open ms,O,H,L,C,quote volume."""
    source = _ms(discovery.get('observedAt'))
    out = dict(observed_ms=now_ms, source_ms=source, ranked=0, fresh=0, stale=0,
               alternate=0, mapped=0, attempted=0, complete=0, errors={}, results={})
    errors = Counter()
    assets = discovery.get('assets') or []
    coverage = discovery.get('coverage') or {}
    if (not 0 < len(assets) <= 1000 or coverage.get('rankCoverage', {}).get('status') not in ('complete','partial')
            or any(not isinstance(a, dict) or type(a.get('rank')) is not int
                   or not isinstance(a.get('id'), str) or not a['id'] for a in assets)
            or len({a['id'] for a in assets}) != len(assets)
            or len({a['rank'] for a in assets}) != len(assets)
            or any(not 1 <= a['rank'] <= 1000 for a in assets)):
        out['errors']['invalid_universe'] = 1
        return out
    out['ranked'] = len(assets)
    blocked = set(coverage.get('duplicateIds',[]))
    ambiguous = set(coverage.get('duplicateRanks',[]))
    if len(assets) < 1000 or coverage['rankCoverage']['status'] != 'complete' or blocked or ambiguous:
        out['status'] = 'Unvollständig, nur Beobachtung'
        out['missing_ranks'] = sorted(set(range(1,1001)) - {a['rank'] for a in assets})
        errors['missing_ranks'] = len(out['missing_ranks'])
    if not 0 <= now_ms - source <= HOUR // 2:
        out['stale'] = len(assets)
        out['errors']['invalid_snapshot_time'] = 1
        return out

    marks = (coverage.get('alternatePrices') or {}).get('marks') or {}
    mapped = []
    symbols = Counter()
    for a in assets:
        price = (a.get('metrics') or {}).get('priceUsd')
        if (a.get('fresh') is True and type(price) in (int, float)
                and math.isfinite(price) and price > 0
                and 0 <= now_ms - _ms(a.get('observedAt')) <= HOUR // 2):
            out['fresh'] += 1
        else:
            out['stale'] += 1
            # Diagnostic only. A candidate mark cannot turn a stale primary quote fresh.
            out['alternate'] += int(a['id'] in marks)
        m = (a.get('intervals') or {}).get('market') or {}
        if m.get('exchange') == 'okx':
            symbols[m.get('symbol')] += 1
        if a['id'] in blocked or a['rank'] in ambiguous:
            errors['ambiguous_identity'] += 1
            continue
        if a['rank'] <= 100:
            continue
        base = str(a.get('symbol') or '').upper()
        if (m.get('exchange') != 'okx' or m.get('quote') != 'USDT'
                or not re.fullmatch('[A-Z0-9]{1,32}', base) or m.get('base') != base
                or m.get('symbol') != base + '-USDT'
                or m.get('baseCoinId', a['id']) != a['id']
                or m.get('identitySource') not in ('coingecko-okex-bulk','coingecko-okex-ticker')
                or not 0 <= now_ms - _ms(m.get('observedAt')) <= 72 * HOUR):
            errors['unverified_mapping'] += 1
            continue
        mapped.append(a)

    def done():
        out['errors'] = dict(errors)
        out['complete'] = len(out['results'])
        return out

    if not mapped:
        return done()
    try:
        instruments = _get('public/instruments', instType='SPOT')
        live = {s['instId'] for s in instruments if s.get('instType') == 'SPOT'
                and s.get('state') == 'live' and s.get('quoteCcy') == 'USDT'
                and s['instId'] == s['baseCcy'] + '-USDT'}
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        errors['missing_instruments'] = len(mapped)
        return done()
    candidates = []
    for a in mapped:
        symbol = a['intervals']['market']['symbol']
        if symbols[symbol] == 1 and symbol in live:
            candidates.append(a)
        else:
            errors['inactive_or_ambiguous'] += 1
    out['mapped'] = len(candidates)
    if len(candidates) > CAP:
        start = (now_ms // HOUR * CAP) % len(candidates)
        errors['capacity'] = len(candidates) - CAP
        candidates = (candidates[start:] + candidates[:start])[:CAP]
    end = now_ms // STEP * STEP
    # Four requests per batch. Leave headroom for the existing scanner.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i in range(0, len(candidates), 4):
            if i:
                time.sleep(0.65)
            tasks = [(a['id'], pool.submit(_observe, a, end)) for a in candidates[i:i+4]]
            for ident, task in tasks:
                out['attempted'] += 1
                try:
                    out['results'][ident] = task.result()
                except (OSError, ValueError, TypeError, IndexError, KeyError,
                        OverflowError, AttributeError) as exc:
                    errors[str(exc) if str(exc) in ('gap','malformed') else 'provider'] += 1
    return done()
