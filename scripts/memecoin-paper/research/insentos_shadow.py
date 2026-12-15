"""Prospective 24h Solana quote study. Both arms share the existing discovery universe."""
import json
from math import isfinite
from pathlib import Path
import sys
import time
from urllib.error import HTTPError

from holder_burn import evidence
from meme_paper_account import FEE, SIZE, UNIT
from new_pool_watch import USDC, spot_quote
from newcomer_research import ERRORS
from newcomer_scanner import market_reader, scan, timestamp

DAY = 86400
TARGETS = (2, 5, 10, 100)


def phase_signal(row, cutoff):
    cap = row.get('marketCapUsd')
    priced = type(cap) in (float, int) and isfinite(cap) and cap > 0
    if row.get('graduatedAt'):
        if timestamp(row['graduatedAt']) <= cutoff and row['dex'] == 'pumpswap':
            return 'migrated', cap >= 30000 if priced else None
        return 'unknown', None
    if row['dex'] != 'pump-fun':
        return 'unknown', None
    curve = row.get('bondingCurve')
    # Operational proxy: last fifth of a percentage-valued curve.
    if type(curve) in (float, int) and 80 <= curve < 100:
        return 'finalStretchProxy', cap >= 10000 if priced else None
    if 0 <= cutoff - timestamp(row['firstPoolAt']) <= 300:
        return 'newPair5m', row['volume'] >= 50
    return 'unknown', None


def quote_failure(exc):
    failure = dict(error=type(exc).__name__, category='unknown')
    if isinstance(exc, HTTPError):
        failure['httpStatus'] = exc.code
        if exc.code == 429:
            failure['category'] = 'rateLimited'
        elif 500 <= exc.code < 600:
            failure['category'] = 'providerUnavailable'
        elif exc.code == 400:
            try:
                payload = json.loads(exc.read(4096))
            except ERRORS:
                payload = None
            if isinstance(payload, dict) and payload.get('errorCode') == 'NO_ROUTES_FOUND':
                failure.update(category='noRoute', providerCode='NO_ROUTES_FOUND')
    elif isinstance(exc, OSError):
        failure['category'] = 'transportError'
    return failure


def update(state, records, now, quote=spot_quote, clock=time.time, audit=evidence):
    if records and any(record['asOf'] <= state.get('lastScanAt', -1) for record in records):
        records = []
    if records:
        state['lastScanAt'] = max(record['asOf'] for record in records)
    active = state.setdefault('signals', {})
    totals = state.setdefault('completed', {})
    for key, entry in list(active.items()):
        if now - entry['at'] < DAY:
            continue
        arm = totals.setdefault(entry['arm'], {'alerts': 0, 'withoutSell': 0, 'hits': {}})
        arm['alerts'] += 1
        arm['withoutSell'] += entry['bestNetAtoms'] is None
        for target in TARGETS:
            k = str(target)
            arm['hits'][k] = arm['hits'].get(k, 0) + (k in entry['hitAt'])
        if 'holderBurn' in entry:
            groups = state.setdefault('holderBurnCompleted', {}).setdefault(entry['arm'], {})
            group = groups.setdefault(entry['holderBurn']['status'],
                                      dict(alerts=0, withoutSell=0, hit2x=0, loss50=0))
            group['alerts'] += 1
            group['withoutSell'] += entry['bestNetAtoms'] is None
            group['hit2x'] += '2' in entry['hitAt']
            low = entry.get('worstNetAtoms')
            group['loss50'] += low is not None and low <= SIZE // 2
        failures = entry.get('classifiedSellFailures', {})
        if failures.get('noRoute', 0):
            state.setdefault('completedNoRouteSignals', []).append(dict(
                arm=entry['arm'], mint=entry['mint'], signalAt=entry['at'],
                windowEnd=entry['at'] + DAY, noRouteProbes=failures['noRoute'],
                sellProbes=entry['sellProbes'], failedSells=entry['failedSells'],
                everHadSellQuote=entry['bestNetAtoms'] is not None, hitAt=entry['hitAt']))
        del active[key]

    decisions = []
    cache = {}

    def probe(src, dst, amount):
        key = (src, dst, amount)
        if key not in cache:
            try:
                value = quote(src, dst, amount)
                cache[key] = dict(at=int(clock()), atoms=value)
            except ERRORS as exc:
                cache[key] = dict(at=int(clock()), **quote_failure(exc))
        return cache[key]

    for record in records:
        row = record['row']
        phase, passes = phase_signal(row, record['asOf'])
        decision = dict(scanAt=record['asOf'], mint=row['mint'], phase=phase, proxyPass=passes,
                        volume5mUsd=row['volume'], marketCapUsd=row.get('marketCapUsd'),
                        baseline=bool(record.get('shortlistRank')), globalFeesPaidSol=None)
        decisions.append(decision)
        check = None
        for arm, fired in [('meridian', decision['baseline']), ('clipProxy', passes)]:
            key = arm + ':' + row['mint']
            if not fired or key in active or now - timestamp(row['firstPoolAt']) > DAY:
                continue
            if check is None:
                check = audit(row, int(clock()))
            buy = probe(USDC, row['mint'], SIZE)
            active[key] = dict(arm=arm, mint=row['mint'], phase=phase, at=now, scanAt=record['asOf'],
                               holderBurn=check, entryDelaySeconds=buy['at']-record['asOf'], buy=buy,
                               bestNetAtoms=None, hitAt={}, failedSells=0, sellProbes=0)
            if 'atoms' in buy:
                active[key]['initialSell'] = probe(row['mint'], USDC, buy['atoms'])

    for entry in active.values():
        qty = entry['buy'].get('atoms')
        if not qty:
            continue
        sell = probe(entry['mint'], USDC, qty)
        entry['lastSell'] = sell
        if sell['at'] >= entry['at'] + DAY:
            continue
        entry['sellProbes'] += 1
        if 'atoms' not in sell:
            entry['failedSells'] += 1
            counts = entry.setdefault('classifiedSellFailures', {})
            category = sell['category']
            counts[category] = counts.get(category, 0) + 1
            continue
        net = sell['atoms'] - 2*FEE
        if 'holderBurn' in entry:
            entry['worstNetAtoms'] = min(entry.get('worstNetAtoms', net), net)
            if net <= SIZE // 2:
                entry.setdefault('firstLoss50At', sell['at'])
        old = entry['bestNetAtoms']
        entry['bestNetAtoms'] = net if old is None else max(net, old)
        for target in TARGETS:
            if net >= SIZE * target:
                entry['hitAt'].setdefault(str(target), sell['at'])
    state.update(asOf=now, decisions=decisions, stakeUsdc=SIZE/UNIT, feePerSideUsdc=FEE/UNIT)
    return state


def main(path):
    state = json.loads(path.read_text()) if path.exists() else {'schema': 1}
    records = []
    def collect(kind, **fields):
        if kind == 'scannerCandidate':
            records.append(fields)
    def scanner_quote(*args):
        try:
            return spot_quote(*args)
        except HTTPError as exc:
            if exc.code != 429:
                raise
            raise ValueError('rate-limited route') from exc

    try:
        scan(collect, quote=scanner_quote, fetch=market_reader(interval=13), ranked_windows_only=True)
        state['discoveryError'] = None
    except ERRORS as exc:
        records.clear()
        state['discoveryError'] = type(exc).__name__
    update(state, records, int(time.time()))
    path.write_text(json.dumps(state, allow_nan=False, sort_keys=True) + '\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
