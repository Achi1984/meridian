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
CAP = 120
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
    from flow import amihud
    impact = amihud([dict(close=x[4],volume=x[5],quote_volume=x[5]) for x in ordered])
    return dict(symbol=symbol, rank=asset['rank'], bars5m=ordered,amihud_5m=impact,
                last15m=[span[0][0], span[0][1], max(b[2] for b in span),
                         min(b[3] for b in span), span[-1][4], volume])


def _page(number):
    url = 'https://api.coingecko.com/api/v3/exchanges/okex/tickers?page=' + str(number)
    with urlopen(Request(url, headers={"User-Agent":"Meridian-discovery/1","Accept":"application/json"}), timeout=5) as response:
        rows = json.loads(response.read(2_000_000))['tickers']
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError('invalid ticker page')
    return rows


def _expand(assets, now, out, errors):
    """Ephemeral provider ID attestations only. Never modify the source snapshot."""
    owners, symbols, matches = {}, {}, {}
    out['pages'] = []
    for offset in range(2):
        page = 2 + (now // HOUR + offset) % 3
        out['pages'].append(page)
        try:
            rows = _page(page)
        except (OSError, ValueError, TypeError, KeyError):
            errors['ticker_page_failed'] += 1
            break
        for row in rows:
            if not isinstance(row, dict):
                continue
            base, ident = row.get('base'), row.get('coin_id')
            if (not isinstance(base, str) or not re.fullmatch('[A-Z0-9]{1,32}', base)
                    or not isinstance(ident, str) or not ident or ident == 'tether'
                    or not isinstance(row.get('market'), dict)
                    or row['market'].get('identifier') != 'okex'
                    or row.get('target_coin_id') != 'tether' or row.get('target') != 'USDT'
                    or row.get('is_stale') is not False or row.get('is_anomaly') is not False
                    or not 0 <= now - _ms(row.get('last_fetch_at')) <= 2 * HOUR):
                continue
            owners.setdefault(base, set()).add(ident)
            symbols.setdefault(ident, set()).add(base)
            matches[ident, base] = row['last_fetch_at']
    for a in assets:
        m = (a.get('intervals') or {}).get('market') or {}
        if m.get('exchange') == 'okx' and isinstance(m.get('base'), str):
            owners.setdefault(m['base'], set()).add(a['id'])
            symbols.setdefault(a['id'], set()).add(m['base'])
    conflicts = set()
    rows = []
    for a in assets:
        base, ident = str(a.get('symbol') or '').upper(), a['id']
        if (len(owners.get(base, ())) > 1 or len(symbols.get(ident, ())) > 1
                or (ident in symbols and base not in symbols[ident])):
            conflicts.add(ident)
        elif (a['rank'] > 100 and (ident, base) in matches
              and ((a.get('intervals') or {}).get('market') or {}).get('exchange') != 'okx'):
            market = dict(exchange='okx', symbol=base+'-USDT', base=base, quote='USDT',
                          baseCoinId=ident, identitySource='coingecko-okex-bulk',
                          observedAt=matches[ident, base])
            a = dict(a, intervals=dict(market=market), v12_new=True)
        rows.append(a)
    out['conflicts'] = sorted(conflicts)
    return rows, conflicts


def scan(discovery, now_ms, *, expand=False):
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

    # Candidate identities come from a single observed row plus a verified
    # exchange instrument. Missing ranks stay missing. Keep ambiguous rows in
    # the conflict check, then discard them before requesting any candles.
    if expand:
        assets, conflicts = _expand(assets, now_ms, out, errors)
        blocked.update(conflicts)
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
    out['expanded_ids'] = sorted(a['id'] for a in candidates if a.get('v12_new'))
    out['mapped'] = len(candidates)
    if len(candidates) > CAP:
        errors['capacity'] = len(candidates) - CAP
        candidates = prioritize(candidates,now_ms)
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


def prioritize(candidates, now_ms):
    """Keep the original mappings first without starving new markets at capacity."""
    if len(candidates) <= CAP:
        return list(candidates)
    original = [a for a in candidates if not a.get('v12_new')]
    additional = [a for a in candidates if a.get('v12_new')]
    # Reserve one batch for additional names even if original mappings fill all slots.
    primary = min(len(original), CAP - min(4, len(additional)))

    def rotate(group, slots, step):
        if len(group) <= slots:
            return group
        ordered = sorted(group, key=lambda a: a['id'])
        start = (step * slots) % len(ordered)
        return (ordered[start:] + ordered[:start])[:slots]

    hour = now_ms // HOUR
    # Page selection cycles every three hours. Advance extra slots between
    # repeats of the same pair of pages, even when the window divides the pool.
    return rotate(original, primary, hour) + rotate(additional, CAP-primary, hour//3)
