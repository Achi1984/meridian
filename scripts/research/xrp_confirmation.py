"""Forward-only paired XRPUSDT breakout paper experiment. All timestamps are UTC ms."""
from math import isfinite

STEP = 30 * 60 * 1000
FOUR_HOURS = 8 * STEP
DAY = 48 * STEP
FEE = 0.0005
# Repo futures baseline: 1 bp half-spread plus 10 bps slippage each side.
FRICTION = 0.0011
STOP = 0.02
TARGET = 3 * STOP
RISK = 10.0


def initial(start_ms):
    if not isinstance(start_ms, int) or start_ms % STEP:
        raise ValueError('Start must be a UTC half-hour boundary')
    accounts = {
        arm: dict(cash=1000., equity=1000., peak=1000., drawdown_pct=0., fees=0.,
                  slippage=0., funding=0., trades=0, position=None, pending=None)
        for arm in ('30m', '4h')
    }
    return dict(start_ms=start_ms, next_ms=start_ms // DAY * DAY - DAY, day=None,
                bounds=None, prev_close=None, accounts=accounts, events={})


def mark(account, price):
    equity = account['cash']
    p = account['position']
    if p:
        equity += p['qty'] * (price - p['entry'])
    account['equity'] = equity
    account['peak'] = max(account['peak'], equity)
    account['drawdown_pct'] = max(account['drawdown_pct'], 100 * (1 - equity / account['peak']))


def fill(account, quantity, price):
    execution = price * (1 + (FRICTION if quantity > 0 else -FRICTION))
    fee = abs(quantity) * execution * FEE
    account['fees'] += fee
    account['cash'] -= fee
    account['slippage'] += abs(quantity * (execution - price))
    return execution


def enter(account, event, arm, ts, price):
    side = event['side']
    # Risk in USDT includes entry/stop execution costs at an ordinary non-gap stop.
    stop = price * (1 - side * STOP)
    entry_fill = price * (1 + side * FRICTION)
    stop_fill = stop * (1 - side * FRICTION)
    unit_loss = abs(entry_fill - stop_fill) + (entry_fill + stop_fill) * FEE
    qty = min(RISK / unit_loss, max(0., account['cash']) / (entry_fill * (1 + FEE)))
    if not qty:
        event[arm]['status'] = 'no_capital'
        return
    before = account['cash']
    execution = fill(account, side * qty, price)
    account['position'] = dict(event=event['id'], qty=side * qty, entry=execution,
                               before=before, stop=stop, target=price * (1 + side * TARGET))
    event[arm].update(status='open', entry_ms=ts, entry=execution)
    mark(account, price)


def exit_price(position, opening, high, low):
    long = position['qty'] > 0
    stop, target = position['stop'], position['target']
    if opening <= stop if long else opening >= stop:
        return opening, 'gap_stop'
    if opening >= target if long else opening <= target:
        return target, 'target'
    if (low <= stop if long else high >= stop):
        return stop, 'stop'
    if (high >= target if long else low <= target):
        return target, 'target'
    return None


def schedule(state, event, arm, close_ms):
    account = state['accounts'][arm]
    leg = event[arm]
    leg['signal_ms'] = close_ms
    if account['position'] or account['pending']:
        leg['status'] = 'busy'
    else:
        account['pending'] = event['id']
        leg['status'] = 'pending'


def handle_bar(state, ts, opening, high, low, close, funding):
    midnight = ts // DAY * DAY
    current = state['day']
    if current is None or current['start'] != midnight:
        if current:
            state['bounds'] = [current['low'], current['high']]
        state['day'] = dict(start=midnight, low=low, high=high)
    else:
        current['low'] = min(current['low'], low)
        current['high'] = max(current['high'], high)

    if ts >= state['start_ms']:
        bounds = state['bounds']
        if bounds is None:
            raise ValueError('Missing prior UTC day')
        for arm, account in state['accounts'].items():
            position = account['position']
            if funding and position:
                rate, mark_price = funding
                payment = position['qty'] * rate * mark_price
                account['cash'] -= payment
                account['funding'] += payment
            # A resting target caps execution on favorable gaps. Its excess mark
            # cannot become the account high-water mark before that fill.
            opening_mark = opening
            if position:
                if position['qty'] > 0:
                    opening_mark = min(opening, position['target'])
                else:
                    opening_mark = max(opening, position['target'])
            mark(account, opening_mark)
            if account['pending']:
                event = state['events'][account['pending']]
                account['pending'] = None
                enter(account, event, arm, ts, opening)
            position = account['position']
            if position:
                outcome = exit_price(position, opening, high, low)
                if outcome:
                    price, reason = outcome
                    execution = fill(account, -position['qty'], price)
                    account['cash'] += position['qty'] * (execution - position['entry'])
                    state['events'][position['event']][arm].update(
                        status='closed', exit_bar_ms=ts, exit=execution, reason=reason,
                        net=account['cash'] - position['before'])
                    account['position'] = None
                    account['trades'] += 1
            mark(account, close)

        close_ms = ts + STEP
        for side, label, level in [(1, 'long', bounds[1]), (-1, 'short', bounds[0])]:
            key = f'{midnight}:{label}'
            event = state['events'].get(key)
            beyond = side * (close - level) > 0
            if event is None and beyond and side * (state['prev_close'] - level) <= 0:
                event = dict(id=key, side=side, level=level)
                event['30m'] = {}
                event['4h'] = dict(status='waiting')
                state['events'][key] = event
                schedule(state, event, '30m', close_ms)
            if event and event['4h']['status'] == 'waiting':
                if beyond and close_ms % FOUR_HOURS == 0:
                    schedule(state, event, '4h', close_ms)
                elif close_ms % DAY == 0:
                    event['4h']['status'] = 'unconfirmed'
    state['prev_close'] = close
    state['next_ms'] = ts + STEP


def advance(state, bars, funding):
    """Advance with contiguous completed candles and verified settlement coverage.

    Duplicate prefix candles are ignored on retries. Caller persists only successful
    returns. At boundary settlement, existing positions pay before exits/new entries.
    Drawdown samples opening and closing marked equity and realized fills.
    """
    settlements = {}
    for when, (rate, price) in funding.items():
        when = int(when)
        slot = when // STEP * STEP
        if slot in settlements or when - slot >= 60000:
            raise ValueError('Ambiguous funding boundary')
        rate, price = float(rate), float(price)
        if not isfinite(rate) or abs(rate) >= 1 or not isfinite(price) or price <= 0:
            raise ValueError('Invalid funding')
        settlements[slot] = rate, price
    for row in bars:
        ts, opening, high, low, close = row
        if ts < state['next_ms']:
            continue
        if ts != state['next_ms']:
            raise ValueError(f"Missing candle at {state['next_ms']}")
        opening, high, low, close = map(float, [opening, high, low, close])
        if (not all(isfinite(x) for x in (opening, high, low, close))
                or not 0 < low <= min(opening, close) <= max(opening, close) <= high):
            raise ValueError('Invalid OHLC')
        handle_bar(state, ts, opening, high, low, close, settlements.get(ts))
    return state
