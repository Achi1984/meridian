"""Reconcile the first recorded arm signals to exact paper account intents per frozen member."""
from collections import Counter
from decimal import Decimal


def ledger(account):
    trades = {p['eventId']: p for p in account['positions'].values()}
    trades.update((p['eventId'], p) for p in account['closed'])
    return account['decisions'], trades


def arm(market, at, event, account):
    result = dict(signalAt=at, eventId=event, realizedUSDT=None)
    if at is None:
        return dict(result, status='noSignal')
    if market in ('kucoin', 'binance'):
        return dict(result, status='scanOnly')
    decisions, trades = account
    decision = decisions.get(event)
    if market != 'okx' or not decision:
        return dict(result, status='unresolvedDecision')
    if decision['status'] == 'skipped':
        return dict(result, status='skipped', reason=decision['reason'],
                    capacity=decision.get('capacityAtSkip'))
    trade = trades.get(event)
    if not trade:
        return dict(result, status='unresolvedTrade')
    entry = trade['entryQuote']
    result.update(entryAt=trade['entryAt'], costUSDT=trade['costUSDT'],
                  entryFeeBase=entry.get('buyFeeBase'), feeBpsPerSide=entry.get('feeBpsAssumption'))
    if 'exitAt' not in trade:
        return dict(result, status='open')
    quote = trade.get('lastExitQuote') or {}
    gross, net = quote.get('grossUSDT'), quote.get('netUSDT')
    return dict(result, status='closed', exitAt=trade['exitAt'], exitReason=trade['reason'],
                stopNetUSDT=trade.get('stopNetUSDT'), exitGrossUSDT=gross, exitNetUSDT=net,
                exitFeeUSDT=str(Decimal(gross)-Decimal(net)) if gross is not None and net is not None else None,
                realizedUSDT=trade['netPnlUSDT'])


def reconcile(report, early_account, incumbent_account):
    early, incumbent = ledger(early_account), ledger(incumbent_account)
    windows = list(report['recentCompleted'])
    if report['active']:
        windows.append(report['active'])
    rows, seen = [], set()
    totals = {'early': Decimal(0), 'breakout': Decimal(0)}
    states = {name: Counter() for name in totals}
    paired, delta = 0, Decimal(0)
    for window in windows:
        for signal in window['signalsAndRunners']:
            asset, start = signal['asset'], window['startAt']
            key = (start, asset)
            if key in seen or (signal['earlyAt'] is None and signal['breakoutAt'] is None):
                continue
            seen.add(key)
            market, threshold = signal.get('exchange'), signal['thresholdAt']
            if threshold is not None:
                outcome = 'observed20'
            elif report['asOf'] < window['endAt']:
                outcome = 'pendingHorizon'
            elif signal.get('completePriceWindow'):
                outcome = 'completeWithout20'
            else:
                outcome = 'incompleteEvidence'
            row = dict(windowStartAt=start, windowEndAt=window['endAt'], asset=asset,
                       symbol=signal['symbol'], exchange=market, thresholdAt=threshold, outcome=outcome,
                       earlyLeadMs=(signal['breakoutAt']-signal['earlyAt'] if signal['breakoutAt'] is not None
                                    and signal['earlyAt'] is not None else None))
            early_id = f'early:{start}:{asset}' if signal['earlyAt'] is not None else None
            row['early'] = arm(market, signal['earlyAt'], early_id, early)
            row['breakout'] = arm(market, signal['breakoutAt'], signal.get('breakoutEventId'), incumbent)
            for name in totals:
                result = row[name]
                states[name][result['status']] += 1
                result['signalOutcome'] = signal[name+'Outcome']
                entry = result.get('entryAt')
                if entry is not None and threshold is not None:
                    gap = signal.get('firstMissingCloseAt')
                    result['entryTiming'] = ('atOrAfterObserved20' if entry >= threshold else
                                             'timingUnknown' if gap is not None and gap <= entry else 'before20')
                if result['status'] == 'closed':
                    totals[name] += Decimal(result['realizedUSDT'])
            row['pairedClosedDeltaUSDT'] = None
            if row['early']['status'] == row['breakout']['status'] == 'closed':
                diff = Decimal(row['early']['realizedUSDT']) - Decimal(row['breakout']['realizedUSDT'])
                row['pairedClosedDeltaUSDT'] = str(diff)
                paired += 1
                delta += diff
            rows.append(row)
    return dict(scope='First signal per arm, asset and frozen 24h window; active and retained completed windows',
                episodes=len(rows), statuses={name:dict(count) for name,count in states.items()},
                realizedUSDT={name:str(value) if states[name]['closed'] else None for name,value in totals.items()},
                bothClosed=paired, pairedClosedDeltaUSDT=str(delta) if paired else None, rows=rows)
