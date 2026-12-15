"""Third BTC paper book, prospectively scored against two fresh-start controls."""
import argparse
import json
import re
from math import isclose
from pathlib import Path

import btc_dca_replay as engine
import btc_entry_forward as original
from btc_entry_quartile import confirms
from btc_dca_replay import HOUR, DAY


VERSION = 'btc-directional-close-v1'
RULE = 'long: previous close > open; short: previous close < open; reject equality'
BOOKS = ('original', 'quartile', 'directional')


def directional(bar, side):
    return side * (bar[3] - bar[0]) > 0


def announce(source, now):
    original.validate(source)
    start = (now // HOUR + 1) * HOUR
    if not source['proof'] or not source['start'] <= start < source['end']:
        raise ValueError('no prospective overlap with proven original study')
    terms = dict(version=VERSION, rule=RULE, engine=original.ENGINE, announcedAt=now,
                 start=start, end=source['end'], sourceAnnouncement=source['announcementDigest'],
                 initialCashUSDT=1000, controls='independent flat books from matched start')
    return dict(terms=terms, announcementDigest=original.digest(terms), proof=None,
                through=start, coveredHours=0, matchedAccounts=None, trades=None,
                candidates=None, batches=[], superseded=[], phase='announced')


def commit_sha(value):
    if not re.fullmatch('[a-f0-9]{40}', value or ''):
        raise ValueError('invalid data branch revision')
    return value


def validate(state, source):
    terms = state['terms']
    original.validate(source)
    if (original.digest(terms) != state['announcementDigest'] or terms['version'] != VERSION
            or terms['rule'] != RULE or terms['engine'] != original.ENGINE
            or terms['end'] != source['end'] or terms['initialCashUSDT'] != 1000
            or terms['sourceAnnouncement'] != source['announcementDigest']
            or not source['proof'] or terms['start'] != (terms['announcedAt']//HOUR+1)*HOUR):
        raise ValueError('study announcement changed')
    if not terms['start'] <= state['through'] <= terms['end'] or state['through'] != (
            terms['start'] + state['coveredHours']*HOUR):
        raise ValueError('invalid study cursor')


def confirm(state, source, remote, now):
    validate(state, source)
    if state['proof']:
        return state
    commit_sha(remote)
    if now < state['terms']['announcedAt'] or state['coveredHours']:
        raise ValueError('invalid announcement clock or coverage')
    if now >= state['terms']['start']:
        replacement = announce(source, now)
        replacement['superseded'] = state['superseded'] + [dict(commit=remote, terms=state['terms'])]
        return replacement
    state.update(proof=dict(commit=remote, observedAt=now, digest=state['announcementDigest']),
                 phase='scheduled')
    return state


def source_inputs(source):
    rows = source['candles']
    bars = {t: tuple(bar) for t, *bar in rows}
    rates = dict(source['funding'])
    first = source['start']
    if (len(rates) != len(source['funding']) or
            [r[0] for r in rows] != list(range(first-30*DAY, source['through'], HOUR))):
        raise ValueError('incomplete or duplicated source journal')
    for b in source['batches']:
        end = b['through']
        if b['first'] != first or not first < end <= source['through'] or end % HOUR:
            raise ValueError('invalid source batch boundaries')
        first_row = 0 if first == source['start'] else (first-source['start'])//HOUR+720
        batch_rows = rows[first_row:(end-source['start'])//HOUR+720]
        funding = sorted((t,v) for t,v in rates.items() if first <= t < end)
        if original.digest([batch_rows, funding]) != b['receiptDigest']:
            raise ValueError('source batch receipt mismatch')
        first = end
    if first != source['through']:
        raise ValueError('missing source batch')
    for _, due in source['fundingSchedules']:
        if source['start'] <= due < first and due not in rates:
            raise ValueError('missing announced settlement')
    return bars, rates


def evaluate(bars, rates, start, end, schedules):
    filters = dict(original=None, quartile=confirms, directional=directional)
    accounts, trades, candidates = {}, {}, []
    for name, rule in filters.items():
        book = engine.replay(bars, rates, start, end, entry_filter=rule)
        accounts[name] = a = original.account(book, bars, start, end, schedules, rates)
        if not isclose(a['equityUSDT'], 1000+a['realizedNetUSDT']+a['openNetUSDT'],
                       abs_tol=1e-8, rel_tol=0):
            raise ValueError('account reconciliation failed')
        trades[name] = []
        for p in book['episodes']:
            arm = p['arms']['single']
            trades[name].append(dict(entryAt=p['entryAt'], exitAt=p['exitAt'], side=p['side'],
                                     reason=p['exitReason'], lot=arm['starter'], netUSDT=arm['totalNet']))
    for t in range(start, end, HOUR):
        side = engine.regime(bars,t)['direction']
        if not side:
            continue
        stop,_ = engine.setup(bars,t,side)
        if stop is None or side*(bars[t][0]-stop) <= 0:
            continue
        prev = bars[t-HOUR]
        actions = {}
        for name, rule in filters.items():
            events = trades[name]
            occupied = any(p['entryAt'] < t and (p['exitAt'] is None or p['exitAt'] >= t) for p in events)
            accepted = not occupied and (rule is None or rule(prev,side))
            if accepted != any(p['entryAt'] == t for p in events):
                raise ValueError('candidate disagrees with ledger')
            actions[name] = 'occupied' if occupied else 'accepted' if accepted else 'rejected'
        candidates.append(dict(hour=t, side=side, priorHour=t-HOUR, priorOpen=prev[0],
                               priorClose=prev[3], decisions=actions))
    return accounts, trades, candidates


def observe(state, source, remote, now):
    validate(state,source)
    proof = state['proof']
    terms = state['terms']
    if (not proof or not commit_sha(proof['commit']) or proof['digest'] != state['announcementDigest']
            or not terms['announcedAt'] <= proof['observedAt'] < terms['start']):
        raise ValueError('pre-start publication proof required')
    commit_sha(remote)
    start, end = terms['start'], source['through']
    if end > now or (state['coveredHours'] and end < state['through']):
        raise ValueError('future or regressing source journal')
    state['sourceGaps'] = [g for g in source['gaps'] if g['through'] > start]
    state['pendingHours'] = max(0,(min(now//HOUR*HOUR,terms['end'])-max(start,end))//HOUR)
    if end <= start:
        return state
    bars, rates = source_inputs(source)
    seals = [b['receiptDigest'] for b in source['batches']]
    prior = state.get('sourceReceipts', [])
    if prior != seals[:len(prior)]:
        raise ValueError('previously published source evidence changed')
    if end == state['through']:
        return state
    accounts, trades, candidates = evaluate(bars,rates,start,end,source['fundingSchedules'])
    state['batches'].append(dict(first=state['through'],through=end,sourceCommit=remote,observedAt=now))
    state.update(through=end, coveredHours=(end-start)//HOUR, matchedAccounts=accounts,
                 trades=trades, candidates=candidates, sourceReceipts=seals,
                 sourceLifetime=dict(start=source['start'],through=end,accounts=source['accounts']),
                 funding=[r for r in source['funding'] if start<=r[0]<end],
                 phase='final' if end==terms['end'] else 'observing')
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['announce','confirm','observe'])
    parser.add_argument('file', type=Path)
    parser.add_argument('source', type=Path)
    parser.add_argument('--remote')
    args = parser.parse_args()
    source = json.loads(args.source.read_bytes())
    now = original.now_ms()
    if args.operation == 'announce':
        if args.file.exists():
            raise ValueError('refusing to overwrite an existing study')
        state = announce(source, now)
    else:
        state = json.loads(args.file.read_bytes())
        operation = confirm if args.operation == 'confirm' else observe
        state = operation(state, source, args.remote, now)
    args.file.write_text(json.dumps(state, allow_nan=False, separators=(',',':'))+'\n')


if __name__ == '__main__':
    main()
