"""Follow the WLD baseline prospectively with public, confirmed 30m bars and paper fills."""
import argparse
from collections import deque
from copy import deepcopy
import json
from math import isfinite
from pathlib import Path
import time

from macd_cross_paper import _valuation
from volume_replay import DAY_FEE, DAY_NOTIONAL, IMPACT
from wld_gate_replay import Book, CHANNEL, HOLD, STEP, STOP, TARGET
from wld_gate_run import SYMBOL, completed_bars, iso
from xrp_confirmation_forward import settled_funding


RULES = dict(prior_bars=CHANNEL, bar_minutes=30, stop_pct=STOP*100, target_pct=TARGET*100,
             max_hold_hours=HOLD/3_600_000, initial_usdt=1000, stake_usdt=DAY_NOTIONAL,
             fee_per_side=DAY_FEE, impact_per_side=IMPACT,
             entry='close strictly outside previous channel; modeled next bar open',
             exit='opposing breakout, 24 hours, 2% stop or 6% target; stop first on double touch',
             funding='OKX realized rate multiplied by confirmed 1m opening mark',
             mode='post-admission completed-candle model, including scheduler catch-up; no quote fills')


def snapshot(book, price):
    result = book.report()
    position = book.position
    value = _valuation(position, price) if position else None
    opened = value['netPnl'] - position['funding_paid'] if position else 0.
    return dict(result, peak=book.peak, position=position, unrealized_net=opened,
                equity=1000. + result['net'] + opened, total_net=result['net'] + opened,
                total_funding_paid=result['funding_paid'] + (position['funding_paid'] if position else 0.),
                round_trip_fees_including_open_mark=result['fees'] + (value['fees'] if value else 0.),
                round_trip_slippage_including_open_mark=result['slippage'] - (value['impactPnl'] if value else 0.))


def initial(now):
    start = now // STEP * STEP + STEP
    return dict(schema=1, instrument=SYMBOL, mode='forward_paper', orders_placed=False,
                rules=RULES.copy(), admitted_ms=now, start_ms=start, next_ms=start-CHANNEL*STEP,
                accounts={'baseline':snapshot(Book('baseline'), None)}, last_close=None,
                bounds=[], expected_funding_ms=[], pending=None, signals=0,
                forward_bars=0, catchup_bars=0, observed_ms=now)


def run(previous, now=None):
    query_ms = time.time_ns() // 1_000_000 if now is None else now
    end = query_ms // STEP * STEP
    state = initial(query_ms) if previous is None else deepcopy(previous)
    if state['schema'] != 1 or state['rules'] != RULES or state['instrument'] != SYMBOL:
        raise ValueError('Incompatible WLD paper state')
    begin = state['next_ms']
    if query_ms < state['observed_ms'] or begin > end:
        raise ValueError('Clock or data boundary moved backwards')
    if begin == end:
        return state
    bars = completed_bars(begin, end)
    funding, expected = settled_funding(max(begin,state['start_ms']), end,
                                        state['expected_funding_ms'], symbol=SYMBOL)
    received = time.time_ns() // 1_000_000 if now is None else now
    if received < query_ms:
        raise ValueError('Observed clock moved backwards')
    for ts, (rate, price) in funding.items():
        if ts % STEP or not isfinite(rate) or abs(rate) >= 1 or not isfinite(price) or price <= 0:
            raise ValueError('Invalid WLD funding settlement')
    held = state['accounts']['baseline']
    book = Book('baseline')
    book.position, book.ledger, book.realized = held['position'], held['ledger'], held['net']
    book.peak, book.drawdown = held['peak'], held['drawdown_pct']
    bounds = deque(state['bounds'], maxlen=CHANNEL)
    for ts, opening, high, low, close, _ in bars:
        if ts != state['next_ms']:
            raise ValueError(f'Missing closed WLD candle at {state["next_ms"]}')
        state['next_ms'] = ts + STEP
        state['last_close'] = close
        if ts >= state['start_ms']:
            if len(bounds) != CHANNEL:
                raise ValueError('Incomplete prior 48-bar channel')
            catchup = ts + 2*STEP <= received
            signal = state['pending']
            prior_trade = book.position
            closed_before = len(book.ledger)
            book.process(ts, opening, high, low, close, signal, funding.get(ts))
            entry_tags = {}
            if signal and signal['baseline'] == 'entered':
                entry_tags = dict(entry_receipt_ms=received, entry_catchup=catchup,
                                  signal_observed_ms=signal['observed_ms'])
                if book.position:
                    book.position.update(entry_tags)
            for trade in book.ledger[closed_before:]:
                # Reversal can close both the old and the new leg in this candle.
                origin = entry_tags if trade['entry_ms'] == ts else prior_trade
                for key in ('entry_receipt_ms', 'entry_catchup', 'signal_observed_ms'):
                    trade[key] = origin[key]
                trade.update(exit_receipt_ms=received, exit_catchup=catchup)
            upper = max(b[0] for b in bounds)
            lower = min(b[1] for b in bounds)
            side = int(close > upper) - int(close < lower)
            state['pending'] = None
            if side:
                state['signals'] += 1
                state['pending'] = dict(signal_ms=ts+STEP, observed_ms=received, side=side,
                                        level=upper if side == 1 else lower, approved=True)
            state['forward_bars'] += 1
            state['catchup_bars'] += int(catchup)
        bounds.append([high,low])
    if state['next_ms'] != end:
        raise ValueError(f'Incomplete WLD response at {state["next_ms"]}')
    state.update(bounds=list(bounds), accounts={'baseline':snapshot(book,state['last_close'])},
                 expected_funding_ms=expected, observed_ms=received)
    return state


def summary(state):
    a = state['accounts']['baseline']
    return (f'### {SYMBOL} · 30m breakout · forward paper\n\n'
            f'Prospective start {iso(state["start_ms"])}. Completed bars through '
            f'{iso(state["next_ms"])}. {state["forward_bars"]} forward bars, including '
            f'{state["catchup_bars"]} catch-up bars. All fills are modeled.\n\n'
            f'Equity {a["equity"]:.2f} USDT, realized net {a["net"]:+.2f}, '
            f'open net {a["unrealized_net"]:+.2f}, drawdown {a["drawdown_pct"]:.2f}%, '
            f'{a["trades"]} closed trades, {a["wins"]} winners. '
            f'Net excluding up to three biggest winners {a["net_ex_top3"]:+.2f} USDT.\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--summary', type=Path)
    args = parser.parse_args()
    prior = json.loads(args.previous.read_text()) if args.previous else None
    result = run(prior)
    args.output.write_text(json.dumps(result, allow_nan=False, separators=(',',':')) + '\n')
    if args.summary:
        args.summary.write_text(summary(result))
