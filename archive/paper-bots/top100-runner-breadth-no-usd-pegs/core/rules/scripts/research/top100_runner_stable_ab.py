"""Fresh paired Top-100 spot books with the USD-peg exclusion as their sole rule difference."""
from collections import Counter
from fractions import Fraction

from top100_runner_breadth import DOLLAR_PEGS, summarize
from top100_runner_capacity import capacity_class
from top100_runner_coverage import millis
from top100_runner_equity import signed

ARMS = ('baseline', 'excludeUsdStablecoins')


class QuoteRound:
    """Replay the same success or failure, with its original receipt clock, to both books."""
    def __init__(self, fetch, clock, now):
        self.fetch = fetch
        self.clock = clock
        self.received = now
        self.cache = {}

    def book(self, symbol):
        if symbol not in self.cache:
            try:
                result = self.fetch(symbol)
            except (OSError, ValueError, IndexError, KeyError, TypeError) as exc:
                result = exc
            self.cache[symbol] = result, self.clock()
        result, self.received = self.cache[symbol]
        if isinstance(result, Exception):
            raise result
        return result

    def receipt_time(self):
        return self.received


def occupants_before_entries(account, freshly_decided):
    # advance evaluates all exits first, then admissions in signal order. New
    # entries stay open until the next round, including symbols just re-entered.
    return {p['eventId']: p for p in account['positions'].values()
            if p['eventId'] not in freshly_decided}


def record_divergences(study, events, excluded):
    baseline, filtered = (study['accounts'][arm] for arm in ARMS)
    fresh = {e['eventId'] for e in events}
    held = occupants_before_entries(baseline, fresh)
    held_filtered = occupants_before_entries(filtered, fresh)
    events_to_fills = [{p['eventId']: p for p in a['positions'].values()}
                       for a in (baseline, filtered)]
    for event in events:
        key = event['eventId']
        base = baseline['decisions'][key]
        treatment = filtered['decisions'][key]
        base_buy = base['status'] == 'paper_entry'
        filtered_buy = treatment['status'] == 'paper_entry'
        if filtered_buy and not base_buy:
            stable = [dict(eventId=p['eventId'], asset=p['asset'], symbol=p['symbol'])
                      for p in held.values() if p['asset'] in excluded]
            cause = capacity_class(base)
            evidence = dict(eventId=key, asset=event['id'], symbol=treatment['symbol'],
                            baselineReason=base.get('reason'), capacityClass=cause,
                            checkedAt=base['checkedAt'], detectedAt=base['detectedAt'],
                            baselineStableHoldings=stable,
                            baselineOpenEventIds=sorted(held),
                            filteredOpenEventIds=sorted(held_filtered))
            if cause == 'fiveSlotsOnly' and len(held) == 5 and stable:
                study['replacementEvidence'][key] = evidence
            else:
                study['otherFilteredOnly'][key] = evidence
        if base_buy:
            held[key] = events_to_fills[0][key]
        if filtered_buy:
            held_filtered[key] = events_to_fills[1][key]


def report(study, summaries):
    base, filtered = (study['accounts'][arm] for arm in ARMS)
    base_summary, filtered_summary = (summaries[arm] for arm in ARMS)
    trades = {p['eventId']: p for p in (*filtered['positions'].values(), *filtered['closed'])}
    replacements = []
    closed_count = 0
    realized_sum = open_sum = Fraction(0)
    open_complete = True
    for key, evidence in study['replacementEvidence'].items():
        p = trades[key]
        row = dict(evidence, entryAt=p['entryAt'], costUSDT=p['costUSDT'],
                   exitAt=p.get('exitAt'), realizedNetUSDT=None, openNetUSDT=None)
        if 'exitAt' in p:
            row.update(status='closed', realizedNetUSDT=p['netPnlUSDT'],
                       exitReason=p['reason'])
            realized_sum += Fraction(p['netPnlUSDT'])
            closed_count += 1
        else:
            mark = filtered_summary['marks'][p['symbol']]
            row.update(status='open', markReason=mark['reason'], markAt=mark['quoteAt'])
            if mark['netUSDT'] is None:
                open_complete = False
            else:
                net = Fraction(mark['netUSDT']) - Fraction(p['costUSDT'])
                open_sum += net
                row['openNetUSDT'] = signed(net)
        replacements.append(row)

    excluded = set(study['excludedUsdPegs'])
    stable_closed = [p for p in base['closed'] if p['asset'] in excluded]
    stable_open = [p for p in base['positions'].values() if p['asset'] in excluded]
    stable_realized = sum((Fraction(p['netPnlUSDT']) for p in stable_closed), Fraction(0))
    stable_marks = [(p,base_summary['marks'][p['symbol']]['netUSDT']) for p in stable_open]
    stable_open_net = None
    if all(mark is not None for _,mark in stable_marks):
        stable_open_net = signed(sum((Fraction(mark)-Fraction(p['costUSDT'])
                                     for p,mark in stable_marks), Fraction(0)))
    delta = None
    if filtered_summary['complete'] and base_summary['complete']:
        delta = signed(Fraction(filtered_summary['netUSDT']) - Fraction(base_summary['netUSDT']))
    return dict(startedAt=study['startedAt'], asOf=study['asOf'], paperOnly=True,
                initialCashUSDT='1000', slotsPerArm=5, budgetPerEntryUSDT='100',
                feeBpsPerSide=base['feeBpsPerSide'], excludedUsdPegs=study['excludedUsdPegs'],
                eligibleEvents=len(base['decisions']), arms=summaries, replacements=replacements,
                realizedDeltaUSDT=signed(Fraction(filtered_summary['realizedUSDT'])
                                         - Fraction(base_summary['realizedUSDT'])),
                markedDeltaUSDT=delta, otherFilteredOnly=list(study['otherFilteredOnly'].values()),
                attribution=dict(replacementCount=len(replacements), closedReplacementCount=closed_count,
                    realizedReplacementNetUSDT=signed(realized_sum),
                    openReplacementCount=len(replacements)-closed_count,
                    openReplacementNetUSDT=signed(open_sum) if open_complete else None,
                    stableBaselineEntries=len(stable_closed)+len(stable_open),
                    stableBaselineClosed=len(stable_closed), stableBaselineRealizedNetUSDT=signed(stable_realized),
                    stableBaselineOpenNetUSDT=stable_open_net,
                    otherFilteredOnlyCount=len(study['otherFilteredOnly']),
                    otherFilteredOnlyByReason=dict(Counter(r['baselineReason']
                                                          for r in study['otherFilteredOnly'].values()))))


def update(study, events, now, fetch, current, advance, series=None):
    if not study:
        study.update(startedAt=now, excludedUsdPegs=sorted(DOLLAR_PEGS),
                     replacementEvidence={}, otherFilteredOnly={},
                     accounts={arm:dict(startedAt=now, cashUSDT='1000', positions={},
                                        closed=[], decisions={}, feeBpsPerSide='20') for arm in ARMS})
    if study.get('roundAt', -1) > now:
        raise ValueError('Observation time moved backwards')
    if study.get('roundAt') == now:
        return report(study, study['summaries'])
    excluded = set(study['excludedUsdPegs'])
    baseline, filtered = (study['accounts'][arm] for arm in ARMS)
    eligible = sorted((e for e in events if e['type'] == 'breakout' and 1 <= e['rank'] <= 100
                       and study['startedAt'] <= millis(e['detectedAt']) <= now
                       and e['eventId'] not in baseline['decisions']),
                      key=lambda e:(e['detectedAt'],e['eventId']))
    # Multiple immutable scanner archives may contain the same event.
    unique = {}
    for event in eligible:
        unique.setdefault(event['eventId'], event)  # Existing runner keeps its first decision.
    eligible = list(unique.values())
    shared = QuoteRound(fetch, current, now)
    passed = []
    for event in eligible:
        if event['id'] in excluded:
            filtered['decisions'][event['eventId']] = dict(asset=event['id'], rank=event['rank'],
                symbol=(event.get('market') or {}).get('symbol'), detectedAt=millis(event['detectedAt']),
                checkedAt=now, status='skipped', reason='usd_peg')
        else:
            passed.append(event)
    for account, candidates in ((baseline,eligible),(filtered,passed)):
        shared.received = now
        advance(account, candidates, now, shared.book, shared.receipt_time, series)
    record_divergences(study, eligible, excluded)
    study['asOf'] = current()
    study['roundAt'] = now
    for account in study['accounts'].values():
        account['asOf'] = study['asOf']
    study['summaries'] = {arm:summarize(a) for arm,a in study['accounts'].items()}
    return report(study, study['summaries'])
