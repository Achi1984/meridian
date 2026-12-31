"""Read-only WLD baseline position projection, following wld_gate_replay.Book.

'at' is the model bar start, never a receipt or a known timestamp of execution.
No funding or profit is inferred. An unfinished bar may change its exit reason.
"""
from collections import deque
from math import isclose, isfinite

STEP = 1_800_000
CHANNEL = 48
HOLD = CHANNEL * STEP
RULES = dict(prior_bars=CHANNEL, bar_minutes=30, stop_pct=2., target_pct=6.,
             max_hold_hours=24., initial_usdt=1000, stake_usdt=100,
             fee_per_side=.0008, impact_per_side=.0005,
             entry='close strictly outside previous channel; modeled next bar open',
             exit='opposing breakout, 24 hours, 2% stop or 6% target; stop first on double touch',
             funding='OKX realized rate multiplied by confirmed 1m opening mark',
             mode='post-admission completed-candle model, including scheduler catch-up; no quote fills')


def _price(value):
    return type(value) in (float, int) and isfinite(value) and value > 0


def _position(start, side, opening):
    if type(side) != int or side not in (-1, 1) or not _price(opening):
        raise ValueError('invalid WLD position')
    entry = opening * (1 + side * RULES['impact_per_side'])
    return dict(start=start, side=side, entry=entry, qty=RULES['stake_usdt']/entry)


def _levels(p):
    return p['entry']*(1-p['side']*.02), p['entry']*(1+p['side']*.06)


def project(state, bars):
    """Project a verified history prefix plus at most one final partial candle."""
    expected = state['next_ms']
    if (state['schema'] != 1 or state['rules'] != RULES or state['mode'] != 'forward_paper'
            or state['instrument'] != 'WLD-USDT-SWAP' or state['orders_placed'] is not False
            or type(expected) != int or expected % STEP or expected < state['start_ms']
            or state['observed_ms'] < expected or not bars):
        raise ValueError('WLD state or coverage')
    bounds = deque(state['bounds'], maxlen=CHANNEL)
    if len(state['bounds']) != CHANNEL or any(
            not (_price(h) and _price(l) and h >= l) for h, l in bounds):
        raise ValueError('invalid WLD channel')
    signal = state['pending']
    side = None
    if signal is not None:
        side = signal['side']
        if (signal['signal_ms'] != expected or type(side) != int or side not in (-1, 1)
                or signal['approved'] is not True):
            raise ValueError('invalid WLD pending signal')
    seed = state['accounts']['baseline']['position']
    p = None
    if seed is not None:
        p = _position(seed['entryAt'], seed['side'], seed['entryMid'])
        stop, target = _levels(p)
        if (type(p['start']) != int or p['start'] % STEP or not 0 < expected-p['start'] <= HOLD
                or p['start'] < state['start_ms'] or not all(
                    _price(seed[k]) and isclose(seed[k], v, rel_tol=1e-12)
                    for k, v in [('entryFill', p['entry']), ('quantity', p['qty']),
                                 ('stop', stop), ('target', target)])):
            raise ValueError('invalid WLD open ledger')
    events = []
    for i, (t, opening, high, low, close, _, confirmed) in enumerate(bars):
        if (type(t) != int or t != expected or type(confirmed) != bool
                or (not confirmed and i != len(bars)-1)
                or not all(map(_price, (opening, high, low, close)))
                or not low <= min(opening, close) <= max(opening, close) <= high):
            raise ValueError('invalid WLD candle')
        same = p is not None and p['side'] == side
        if p:
            stop, target = _levels(p)
            reason = None
            if p['side']*(opening-stop) <= 0:
                reason = 'gap_stop'
            elif p['side']*(opening-target) >= 0:
                reason = 'target'
            elif side and not same:
                reason = 'opposing_breakout'
            elif t-p['start'] >= HOLD:
                reason = 'time'
            if reason:
                events.append(dict(at=t, action='exit', reason=reason, side=p['side'],
                                   provisional=not confirmed))
                p = None
        if side and not same:
            p = _position(t, side, opening)
            events.append(dict(at=t, action='entry', side=side, provisional=not confirmed))
        if p:
            stop, target = _levels(p)
            adverse, favorable = (low, high) if p['side'] == 1 else (high, low)
            if p['side']*(adverse-stop) <= 0 or p['side']*(favorable-target) >= 0:
                reason = 'stop' if p['side']*(adverse-stop) <= 0 else 'target'
                events.append(dict(at=t, action='exit', reason=reason, side=p['side'],
                                   provisional=not confirmed))
                p = None
        if confirmed:
            side = int(close > max(h for h, l in bounds))-int(close < min(l for h, l in bounds))
            bounds.append((high, low))
        expected += STEP
    return p, events
