"""Recompute paired trades from prices independently of the signal engine."""
from math import fsum, isclose, isfinite

BAR = 900000
ARMS = {(delay, reverse) for delay in range(3) for reverse in (False, True)}


def _number(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError('non-finite or invalid number')
    return value


def _check(bars, rates, rows):
    if not isinstance(rates, dict) or any(type(t) != int for t in rates):
        raise ValueError('funding timestamps must be integer milliseconds')
    signals = {}
    for row in rows:
        idea, i, delay = row['idea'], row['i'], row['delay']
        reverse, side = row['reverse'], row['side']
        if (idea not in ('lag', 'runner', 'short') or type(i) != int or i < 0
                or i + 6 >= len(bars) or type(delay) != int or delay not in range(3)
                or type(reverse) != bool or type(side) != int or side not in (-1, 1)):
            raise ValueError('invalid signal coordinates')
        pair = signals.setdefault((idea, i), {})
        if (delay, reverse) in pair:
            raise ValueError('duplicate arm')
        pair[delay, reverse] = -side if reverse else side

        offset = i + delay
        candles = bars[offset:offset+5]
        start = candles[0]['time']
        if any(type(bar['time']) != int or bar['time'] != start + j*BAR
               for j, bar in enumerate(candles)):
            raise ValueError('nonconsecutive candles')
        entry = _number(candles[0]['open'])
        if entry <= 0:
            raise ValueError('invalid entry')
        # Mark 1,000 USDT of exposure at each open. Funding is settled before
        # opening a position and before closing one at the same timestamp.
        marks = [1000 * _number(bar['open']) / entry for bar in candles[1:]]
        funding = side * fsum(mark * _number(rates.get(bar['time'], 0))
                              for mark, bar in zip(marks, candles[1:]))
        before_cost = side * (marks[-1] - 1000) - funding
        costs = (1000 + marks[-1]) * .0007
        swings = [0.]
        for bar in candles[:-1]:
            lo, hi = _number(bar['low']), _number(bar['high'])
            if not 0 < lo <= bar['open'] <= hi:
                raise ValueError('invalid candle bounds')
            swings.extend(side * 1000 * (px / entry - 1) for px in (lo, hi))
        expected = dict(net=before_cost - costs, stress=before_cost - 2*costs,
                        mfe=max(swings), mae=min(swings))
        for field, target in expected.items():
            if not isclose(_number(row[field]), target, abs_tol=1e-8, rel_tol=1e-12):
                raise ValueError(f'{field} mismatch at {idea}/{i}/{delay}/{reverse}')

    next_free = {}
    for (idea, i), pair in sorted(signals.items()):
        if pair.keys() != ARMS or len(set(pair.values())) != 1:
            raise ValueError('missing or inconsistent arm')
        # All delays are complete, so adding a constant delay to each entry
        # preserves the same spacing within every idea/delay path.
        if i < next_free.get(idea, 0):
            raise ValueError('overlapping trades')
        next_free[idea] = i + 4
    return True


def verify(bars, rates, rows):
    """Raise ValueError for a malformed ledger or disagreement in any arm."""
    try:
        return _check(bars, rates, rows)
    except (KeyError, TypeError, IndexError, ArithmeticError, AttributeError) as exc:
        raise ValueError('invalid replay input') from exc


def diagnoses(bars, rates, rows):
    """Independently mark three interim opens and the exploratory close rule."""
    for r in rows:
        k=r['i']+r['delay']
        direction=r['side']
        start=bars[k]['open']
        balance=0.
        marks=[]
        first=None
        for offset in (1,2,3):
            current=bars[k+offset]
            value=1000*current['open']/start
            balance+=value*rates.get(current['time'],0)
            marks.append(direction*(value-1000-balance)-.0007*(value+1000))
            if first is None and direction*(bars[k+offset-1]['close']-start)>=.005*start:
                first=marks[-1]
        if not isclose(max(marks),r['interim'],abs_tol=1e-8):
            raise ValueError('bad interim')
        if not isclose(first if first is not None else r['net'],r['exit_test'],abs_tol=1e-8):
            raise ValueError('bad close rule')
        if r['net']>=0:
            expected='not_loss'
        elif max(marks)>0:
            expected='gave_back'
        elif r['net']+r['cost']>=0:
            expected='costs'
        else:
            expected='intrabar_only' if r['mfe']>0 else 'adverse'
        if r['reason']!=expected:
            raise ValueError('bad diagnosis')
