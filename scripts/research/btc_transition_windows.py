"""Non-overlapping event windows on existing BTC hybrid and short-only books."""
from math import fsum

from btc_compound_paper import HOUR

WINDOW = 24 * HOUR
ARMS = ('hybrid', 'shortOnly')
LABELS = {-1: 'bear', 0: 'neutral', 1: 'bull'}


def new_study(start):
    return dict(observedFrom=start, horizonHours=24, previousDirection=None,
                windows=[], overlappingSwitches=[])


def start_if_switched(study, t, direction, books):
    previous = study['previousDirection']
    study['previousDirection'] = direction
    if previous is None or previous == direction:
        return
    change = dict(at=t, transition=LABELS[previous]+'To'+LABELS[direction].capitalize())
    windows = study['windows']
    if windows and t < windows[-1]['end']:
        study['overlappingSwitches'].append(change)
        return
    marks = {}
    for arm in ARMS:
        book = books[arm]
        equity = book['compound']['equity']  # last closed bar, before switch-bar actions
        marks[arm] = dict(startEquity=equity, peak=equity, equity=equity, netUSDT=0.,
                          maxDrawdownUSDT=0., maxDrawdownFraction=0.,
                          startingSide=book['sign'] if book['position'] else 0)
    windows.append(dict(**change, end=t+WINDOW, through=t, status='pending', arms=marks))


def mark(study, through, books):
    if not study['windows']:
        return
    win = study['windows'][-1]
    if win['status'] != 'pending':
        return
    if through != win['through']+HOUR or through > win['end']:
        raise ValueError('transition window missed an hourly equity mark')
    win['through'] = through
    for arm in ARMS:
        a = win['arms'][arm]
        equity = books[arm]['compound']['equity']
        a['equity'] = equity
        a['netUSDT'] = equity-a['startEquity']
        a['peak'] = max(a['peak'], equity)
        a['maxDrawdownUSDT'] = max(a['maxDrawdownUSDT'], a['peak']-equity)
        a['maxDrawdownFraction'] = max(a['maxDrawdownFraction'], 1-equity/a['peak'])
    if through == win['end']:
        win['status'] = 'complete'
        hybrid, short = [win['arms'][k] for k in ARMS]
        win['netDifferenceUSDT'] = hybrid['netUSDT']-short['netUSDT']
        win['drawdownDifferencePp'] = 100*(hybrid['maxDrawdownFraction']-short['maxDrawdownFraction'])


def report(study, final=False):
    windows = study['windows']
    if final and windows and windows[-1]['status'] == 'pending':
        windows[-1]['status'] = 'censored'
    complete = [w for w in windows if w['status'] == 'complete']
    count = len(complete)
    study['summary'] = dict(completed=count,
                            pending=sum(w['status']=='pending' for w in windows),
                            censored=sum(w['status']=='censored' for w in windows),
                            overlapsSkipped=len(study['overlappingSwitches']),
                            sumNetDifferenceUSDT=fsum(w['netDifferenceUSDT'] for w in complete) if count else None,
                            meanDrawdownDifferencePp=fsum(w['drawdownDifferencePp'] for w in complete)/count if count else None,
                            hybridNetWins=sum(w['netDifferenceUSDT']>0 for w in complete))
    by_transition = {}
    for key in sorted({w['transition'] for w in complete}):
        rows = [w for w in complete if w['transition'] == key]
        by_transition[key] = dict(count=len(rows),
                                  hybridNetUSDT=fsum(w['arms']['hybrid']['netUSDT'] for w in rows),
                                  shortOnlyNetUSDT=fsum(w['arms']['shortOnly']['netUSDT'] for w in rows),
                                  sumNetDifferenceUSDT=fsum(w['netDifferenceUSDT'] for w in rows),
                                  meanDrawdownDifferencePp=fsum(w['drawdownDifferencePp'] for w in rows)/len(rows))
    study['byTransition'] = by_transition
    return study
