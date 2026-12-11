"""BTC 15m MACD comparison. Both arms share crossover times, execution and costs."""
from math import isfinite

from macd_cross_paper import _candle, _position, _valuation
from macd_cross_replay import WARMUP
from volume_replay import BAR

HOUR = 4 * BAR
PERIOD = 200
ARMS = ('baseline', 'filtered')


def initial(start_ms):
    if not isinstance(start_ms, int) or start_ms % BAR:
        raise ValueError('Start must be a quarter-hour boundary')
    accounts = {
        arm: dict(equity=1000., peak=1000., drawdown_pct=0., trades=0,
                  realized_net=0., funding=0., fees=0., slippage=0.,
                  position=None)
        for arm in ARMS
    }
    return dict(start_ms=start_ms, next_ms=start_ms // HOUR * HOUR - PERIOD * HOUR,
                accounts=accounts, events={}, pending={}, shadows={},
                hour=dict(n=0, seed_sum=0., close=None, ema=None, close_ms=None),
                macd=dict(n=0, fast=None, slow=None, signal=0., diff=0.),
                last_observed_ms=None, missed_observation_bars=0)


def update_hour(hour, close_ms, price):
    if close_ms % HOUR:
        return
    hour['n'] += 1
    hour['close'] = price
    hour['close_ms'] = close_ms
    if hour['n'] <= PERIOD:
        hour['seed_sum'] += price
        if hour['n'] == PERIOD:
            hour['ema'] = hour['seed_sum'] / PERIOD
    else:
        hour['ema'] += (price - hour['ema']) * 2 / (PERIOD + 1)


def update_macd(macd, price):
    # Incremental form of macd_cross_replay.crossover_signals, seeded from
    # precisely WARMUP pre-activation closes, using its zero-cross semantics.
    if macd['n'] == 0:
        macd['fast'] = macd['slow'] = price
    macd['fast'] += (price - macd['fast']) * 2 / 13
    macd['slow'] += (price - macd['slow']) * 2 / 27
    line = macd['fast'] - macd['slow']
    macd['signal'] += (line - macd['signal']) * 2 / 10
    previous = macd['diff']
    current = line - macd['signal']
    macd['diff'] = current
    macd['n'] += 1
    if macd['n'] <= WARMUP:
        return 0
    return int(previous <= 0 < current) - int(previous >= 0 > current)


def mark(account, price):
    p = account['position']
    open_pnl = _valuation(p, price)['netPnl'] - p['funding_paid'] if p else 0.
    account['equity'] = 1000 + account['realized_net'] + open_pnl
    account['peak'] = max(account['peak'], account['equity'])
    account['drawdown_pct'] = max(account['drawdown_pct'], 100 * (1 - account['equity'] / account['peak']))


def close_trade(state, arm, ts, price, reason):
    account = state['accounts'][arm]
    p = account['position']
    valuation = _valuation(p, price)
    net = valuation['netPnl'] - p['funding_paid']
    account['realized_net'] += net
    account['trades'] += 1
    account['fees'] += valuation['fees']
    account['slippage'] -= valuation['impactPnl']
    leg = state['events'][p['event']][arm]
    leg.update(status='closed', exit_ms=ts, exit_fill=valuation['exitFill'],
               gross=valuation['grossPnl'], fees=valuation['fees'],
               slippage=-valuation['impactPnl'], funding_paid=p['funding_paid'],
               net=net, reason=reason)
    account['position'] = None


def execute(state, ts, price):
    key = state['pending'].pop(str(ts), None)
    if key is None:
        return
    event = state['events'][key]
    for source, shadow in list(state['shadows'].items()):
        if shadow['side'] != event['side']:
            result = _valuation(shadow, price)
            state['events'][source]['shadow'].update(
                status='closed', exit_ms=ts, exit_fill=result['exitFill'],
                gross=result['grossPnl'], slippage=-result['impactPnl'], fees=result['fees'],
                funding_paid=shadow['funding_paid'], net=result['netPnl']-shadow['funding_paid'])
            del state['shadows'][source]
    if not event['approved']:
        shadow = _position(event['side'], price, ts)
        shadow['funding_paid'] = 0.
        state['shadows'][key] = shadow
        event['shadow'] = dict(status='open', entry_ms=ts, entry_fill=shadow['entryFill'])
    for arm in ARMS:
        account = state['accounts'][arm]
        p = account['position']
        if p and p['side'] != event['side']:
            close_trade(state, arm, ts, price, 'cross')
        leg = event[arm]
        if arm == 'filtered' and not event['approved']:
            leg['status'] = 'rejected'
        elif account['position']:
            leg['status'] = 'already_held'
        else:
            p = _position(event['side'], price, ts)
            p.update(event=key, funding_paid=0.)
            account['position'] = p
            leg.update(status='open', entry_ms=ts, entry_fill=p['entryFill'])


def observe(state, close_ms, side, received, hour):
    approved = side * (hour['close'] - hour['ema']) > 0
    key = str(close_ms)
    eligible = (received // BAR + 1) * BAR
    old_key = state['pending'].get(str(eligible))
    if old_key is not None:
        old = state['events'][old_key]
        for arm in ARMS:
            old[arm]['status'] = 'superseded'
    state['events'][key] = dict(
        signal_ms=close_ms, observed_ms=received, side=side,
        hour_ms=hour['close_ms'], hour_close=hour['close'], ema=hour['ema'],
        approved=approved, timing='late' if received >= close_ms + BAR else 'on_time',
        eligible_ms=eligible, baseline=dict(status='pending'), filtered=dict(status='pending'))
    state['pending'][str(eligible)] = key


def advance(state, bars, funding, observed_at):
    """Apply contiguous completed 15m bars and known BTC funding settlements.

    Caller verifies historical funding coverage and persists successful batches
    atomically. Funding is signed: a positive payment reduces equity. Timestamps
    within the first minute of a bar are treated as boundary settlement preceding
    any modeled orders. DD uses bar-open/close equity net of modeled exit costs.
    """
    if not isinstance(observed_at, int) or observed_at < (state['last_observed_ms'] or 0):
        raise ValueError('Invalid data receipt time')
    settlements = {}
    for when, (rate, price) in funding.items():
        when = int(when)
        slot = when // BAR * BAR
        rate, price = float(rate), float(price)
        if (when - slot >= 60000 or slot in settlements or not isfinite(rate)
                or abs(rate) >= 1 or not isfinite(price) or price <= 0):
            raise ValueError('Invalid funding settlement')
        settlements[slot] = rate, price
    new_signals = []
    for row in bars:
        ts, opening, _, _, close = _candle(row)
        if ts < state['next_ms']:
            continue
        close_ms = ts + BAR
        if ts != state['next_ms'] or close_ms > observed_at:
            raise ValueError(f'Incomplete candle coverage at {state["next_ms"]}')
        update_hour(state['hour'], close_ms, close)
        if ts >= state['start_ms'] - WARMUP * BAR:
            side = update_macd(state['macd'], close)
        else:
            side = 0
        if ts >= state['start_ms']:
            if ts in settlements:
                rate, price = settlements[ts]
                for shadow in state['shadows'].values():
                    shadow['funding_paid'] += shadow['side'] * shadow['quantity'] * rate * price
            for account in state['accounts'].values():
                p = account['position']
                if ts in settlements and p:
                    rate, price = settlements[ts]
                    paid = p['side'] * p['quantity'] * rate * price
                    p['funding_paid'] += paid
                    account['funding'] += paid
                mark(account, opening)
            execute(state, ts, opening)
            for account in state['accounts'].values():
                mark(account, opening)
                mark(account, close)
            if observed_at >= close_ms + BAR:
                state['missed_observation_bars'] += 1
            if side:
                # Any already scheduled fill in this batch was decided before
                # receipt; historical crosses cannot cancel it retroactively.
                new_signals.append((close_ms, side, state['hour'].copy()))
        state['next_ms'] = close_ms
    for close_ms, side, hour in new_signals:
        observe(state, close_ms, side, observed_at, hour)
    state['last_observed_ms'] = observed_at
    return state


def attribution(state):
    """Independently modeled rejected trades; their net is separate from actual arm delta."""
    rejected = [event for event in state['events'].values() if 'shadow' in event]
    legs = [event['shadow'] for event in rejected]
    closed = [leg['net'] for leg in legs if leg['status'] == 'closed']
    accounts = state['accounts']
    realized_delta = accounts['filtered']['realized_net'] - accounts['baseline']['realized_net']
    return dict(closed_rejected=len(closed), missed_winners=sum(net > 0 for net in closed),
                avoided_losers=sum(net < 0 for net in closed), rejected_net=sum(closed),
                open_rejected=sum(leg['status'] == 'open' for leg in legs),
                rejected_no_new_trade=sum(event['baseline']['status'] == 'already_held' for event in rejected),
                realized_net_delta=realized_delta,
                missed_observation_bars=state['missed_observation_bars'],
                superseded_signals=sum(event['baseline']['status'] == 'superseded'
                                       for event in state['events'].values()))
