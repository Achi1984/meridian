"""Read-only evidence for the frozen strategy identities. Never decides whether to disable a job."""
from decimal import Decimal as D
from math import fsum


def check(ok, problem):
    if not ok:
        raise ValueError(problem)


def stats(values):
    gains = fsum(x for x in values if x > 0)
    losses = -fsum(x for x in values if x < 0)
    return dict(closed=len(values), realizedUSDT=fsum(values),
                profitFactor=gains / losses if losses else None)


def stable(state, report):
    check(report['paperOnly'] is True and state['sourceRevision'] == report['sourceRevision']
          and state['asOf'] == report['asOf'] and state['startedAt'] == report['startedAt']
          and set(state['accounts']) == set(report['arms']) == {'baseline', 'excludeUsdStablecoins'},
          'inconsistent Stable A/B inputs')
    positions, metrics = [], {}
    for arm, ledger in state['accounts'].items():
        summary = report['arms'][arm]
        trades, opened = ledger['closed'], ledger['positions']
        check(len(ledger['decisions']) == report['eligibleEvents']
              and len(opened) == summary['open'] and len(trades) == summary['closed']
              and len({p['eventId'] for p in [*trades, *opened.values()]}) == len(trades) + len(opened)
              and all(p['eventId'] in ledger['decisions'] for p in [*trades, *opened.values()])
              and set(summary['marks']) == set(opened) and summary['complete'] is True,
              'missing evidence or inconsistent account')
        realized = sum(D(t['netPnlUSDT']) for t in trades)
        equity = D(ledger['cashUSDT'])
        for symbol, p in opened.items():
            q, mark = p['lastExitQuote'], summary['marks'][symbol]
            check(mark['reason'] is None and mark['quoteAt'] == q['at']
                  and 0 <= state['asOf'] - q['at'] <= 60000
                  and D(q['fullSizeBase']) == D(p['sellBase']) > 0
                  and D(mark['netUSDT']) == D(q['netUSDT']) > 0, 'unverified exit quote')
            equity += D(q['netUSDT'])
            positions.append(dict(arm=arm, status='bei Stopp offen', symbol=symbol, at=q['at'],
                                  bid=q['bid'], qty=p['sellBase'], grossUSDT=q['grossUSDT'],
                                  netValueUSDT=q['netUSDT'], costUSDT=p['costUSDT'],
                                  netPnlUSDT=str(D(q['netUSDT']) - D(p['costUSDT']))))
        check(realized == D(summary['realizedUSDT'])
              and equity == D(summary['liquidationEquityUSDT'])
              and equity - D(report['initialCashUSDT']) == D(summary['netUSDT']),
              'Stable A/B totals mismatch')
        metrics[arm] = dict(stats([float(t['netPnlUSDT']) for t in trades]),
                            decisions=len(ledger['decisions']), netUSDT=summary['netUSDT'],
                            historicalMissingMarks=ledger['missingValuations'])
    return positions, metrics


def scalp(reports, final):
    check(final['phase'] == 'archived' and final.get('position') is None, 'unexpected scalp state')
    all_trades = {}
    for d in reports:
        check(d['start'] == final['start'], 'scalp cohort mismatch')
        for n, trade in enumerate(d['trades'], d['closed'] - len(d['trades'])):
            old = all_trades.get(n, trade)
            check(all(old[key] == trade[key] for key in ('at', 'exitBar', 'entry', 'side', 'exit', 'pnl')),
                  'conflicting trade snapshots')
            all_trades[n] = trade
    check(sorted(all_trades) == list(range(final['closed'])), 'incomplete scalp trade history')
    trades = [all_trades[k] for k in range(final['closed'])]
    metrics = stats([t['pnl'] for t in trades])
    check(abs(1000 + metrics['realizedUSDT'] - final['balance']) < 1e-7, 'scalp balance mismatch')
    return trades, metrics


def grid(d):
    positions, metrics = [], {}
    check(set(d['accountStates']) == {'fixed', 'adaptive', 'model'} and d['phase'] == 'manage_only',
          'wrong grid cohort')
    for arm, a in d['accountStates'].items():
        check(a['btc'] > 0 and a['equity'] > a['cash'], 'invalid BTC quantity')
        mark = (a['equity'] - a['cash']) / a['btc']
        check(not positions or abs(mark - positions[0]['markUSDT']) < 1e-7, 'grid marks differ')
        positions.append(dict(arm=arm, status='bei Stopp offen', symbol='BTC-USDT',
                              at=d['lastClose'], markUSDT=mark, qty=a['btc'],
                              valueUSDT=a['equity'] - a['cash'],
                              basis='(Equity − Cash) / BTC, ohne fiktiven Verkauf'))
        metrics[arm] = dict(fills=a['fills'], cycles=a['cycles'], netUSDT=a['equity'] - 1000)
    return positions, metrics


def reversal(d, events):
    check(d['live'] is False and ('position' in d or 'positions' in d),
          'invalid paper ledger')
    check(not d.get('position') and not d.get('positions'), 'new open position needs its own valuation')
    totals = stats([e['net'] for e in events if e['action'] == 'exit'])
    check(totals['closed'] == d['closed'] and abs(totals['realizedUSDT'] - d['net']) < 1e-7,
          'reversal journal mismatch')
    return totals


def volume(d):
    metrics = {}
    for arm in ('volume', 'cascade'):
        check(not any(m['position'] for m in d[arm]['markets'].values()), 'open volume position')
        stats_arm = stats([event['net'] for event in d[arm]['journal']])
        check(stats_arm['closed'] == d['totals'][arm]['closed']
              and not d['totals'][arm]['open']
              and abs(stats_arm['realizedUSDT'] - d['totals'][arm]['realized']) < 1e-7,
              'volume journal mismatch')
        metrics[arm] = stats_arm
    return metrics
