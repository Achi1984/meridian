"""Forward paper counterfactual for incumbent signals excluded solely by five occupied slots."""
from collections import Counter
from decimal import Decimal

from okx_eea_spot_depth import Unavailable


def capacity_class(decision):
    if decision.get('status') != 'skipped' or decision.get('reason') != 'portfolio_limit':
        return None
    caps = decision.get('capacityAtSkip') or {}
    if caps.get('cashBelowBudget') is True:
        return 'cashAlsoBinding' if caps.get('slotsFull') is True else 'cashOnly'
    if (caps.get('slotsFull') is True and caps.get('openPositions') == 5
            and caps.get('cashBelowBudget') is False):
        return 'fiveSlotsOnly'
    return 'capacityCauseUnverified'


def sixth_slot(rows, started_at):
    """Select one concurrent extra position using the incumbent's decision clock."""
    occupied_until = 0
    selected = []
    skipped = Counter()
    realized = Decimal(0)
    open_net = Decimal(0)
    closed = 0
    for event_id, row in sorted(rows.items(), key=lambda item: (item[1]['baselineCheckedAt'], item[0])):
        decision_at = row['baselineCheckedAt']
        if decision_at < started_at or row['detectedAt'] < started_at:
            continue
        if occupied_until is None or decision_at < occupied_until:
            skipped['occupied'] += 1
            continue
        if row['status'] not in ('open', 'closed'):
            skipped[row['status']] += 1
            continue
        selected.append(event_id)
        if row['status'] == 'closed':
            trade = row['trade']
            occupied_until = trade['exitAt']
            realized += Decimal(trade['netPnlUSDT'])
            closed += 1
        else:
            occupied_until = None
            position = row['position']
            quote = position.get('lastExitQuote') or {}
            if ('netUSDT' in quote and quote.get('at', -1) >
                    position.get('lastExitAttempt', {}).get('at', -1)):
                open_net = Decimal(quote['netUSDT']) - Decimal(position['costUSDT'])
            else:
                open_net = None
    return dict(startedAt=started_at, budgetPerTradeUSDT='100', selectedEventIds=selected,
                closed=closed, open=len(selected)-closed, skipped=dict(skipped),
                realizedNetUSDT=str(realized), lastObservedOpenNetUSDT=None if open_net is None else str(open_net))


def track(study, baseline, events, now, fetch, current, advance, observe_exits):
    study.setdefault('startedAt', now)
    rows = study.setdefault('episodes', {})
    reasons = Counter()
    historical = []
    by_id = {e['eventId']: e for e in events}
    # Independent opportunities may overlap. Reuse a still-fresh public book when
    # multiple outstanding observations concern the same symbol in this pass.
    cached = {}
    def book(symbol):
        pair = cached.get(symbol)
        if pair is None or not 0 <= current() - int(pair[1]['ts']) <= 1000:
            pair = cached[symbol] = fetch(symbol)
        return pair

    for row in rows.values():
        if row['status'] != 'open':
            continue
        symbol = row['symbol']
        account = dict(cashUSDT='0', positions={symbol:row['position']}, closed=[])
        observe_exits(account, book, current)
        if account['closed']:
            row.update(status='closed', trade=account['closed'][0])
            del row['position']

    for event_id, d in baseline['decisions'].items():
        cause = capacity_class(d)
        if cause is None:
            continue
        reasons[cause] += 1
        if cause != 'fiveSlotsOnly':
            continue
        if d['checkedAt'] < study['startedAt']:
            historical.append(event_id)
            continue
        if event_id in rows:
            continue
        row = rows[event_id] = dict(asset=d['asset'], symbol=d['symbol'], detectedAt=d['detectedAt'],
                                    baselineCheckedAt=d['checkedAt'], capacityAtSkip=d['capacityAtSkip'])
        event = by_id.get(event_id)
        if not event:
            row.update(status='missingExecutionEvidence', reason='missing_source_event')
            continue
        # The primary decision has already been made. Its signal clock and the
        # baseline entry deadline still apply even if this observer runs late.
        def entry_book(symbol):
            pair = book(symbol)
            if int(pair[1]['ts']) < d['checkedAt']:
                # A cached quote might predate this decision. Refresh once.
                cached.pop(symbol, None)
                pair = book(symbol)
            if int(pair[1]['ts']) < d['checkedAt']:
                raise Unavailable('book_before_capacity_decision')
            return pair
        isolated = dict(startedAt=d['detectedAt'],cashUSDT='100',feeBpsPerSide=baseline['feeBpsPerSide'],
                        positions={},closed=[],decisions={})
        advance(isolated, [event], current(), fetch=entry_book, current=current)
        evidence = isolated['decisions'].get(event_id, {})
        row['entryDecision'] = evidence
        if isolated['positions']:
            row.update(status='open', position=isolated['positions'][d['symbol']])
        else:
            reason = evidence.get('reason', 'unresolved_entry_decision')
            row.update(status=('costRejected' if reason == 'round_trip_cost_above_one_percent'
                               else 'missingExecutionEvidence'), reason=reason)
    closed = [Decimal(r['trade']['netPnlUSDT']) for r in rows.values() if r['status']=='closed']
    wins, losses = [v for v in closed if v>0], [v for v in closed if v<0]
    study.update(asOf=current(),scope='Independent 100 USDT paper opportunities, including overlapping signals; no capital reallocation',
                 feeBpsPerSide=baseline['feeBpsPerSide'], capacityReasons=dict(reasons),
                 historicalFiveSlotSkipsWithoutStudyQuote=len(historical), historicalEventIds=sorted(historical), statuses=dict(Counter(r['status'] for r in rows.values())),
                 openWithFailedLatestExit=sum(1 for r in rows.values() if r['status']=='open'
                     and r['position'].get('lastExitAttempt',{}).get('at',-1) >=
                     r['position'].get('lastExitQuote',{}).get('at', r['position']['entryAt'])),
                 closedSummary=dict(count=len(closed),wins=len(wins),losses=len(losses),flat=len(closed)-len(wins)-len(losses),
                     missedGainsUSDT=str(sum(wins,Decimal(0))) if closed else None,
                     avoidedLossesUSDT=str(-sum(losses,Decimal(0))) if closed else None,
                     hypotheticalNetUSDT=str(sum(closed,Decimal(0))) if closed else None))
    started_at = study.get('sixthSlot', {}).get('startedAt', now)
    study['sixthSlot'] = sixth_slot(rows, started_at)
    return study
