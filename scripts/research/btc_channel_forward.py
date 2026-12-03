"""Prospective BTC daily-channel paper observations. All fills are sampled OKX quotes."""
import time
from copy import deepcopy
from math import isfinite

from btc_channel_replay import DAY, WARMUP, candles, channel_signal, net_value

FEE = .0005
WINDOW = 15 * 60_000


def apply(state, day, signal, quote, decision, *, allow_entries=True):
    side, exit_side, atr = signal
    bid, ask = quote["bid"], quote["ask"]
    stamp = quote["observedAt"]
    if not (0 < bid <= ask and isfinite(ask) and decision <= quote["at"] and stamp//DAY*DAY == day):
        raise ValueError("invalid post-decision quote")
    if stamp <= state.get("checkedAt", 0):
        return
    new_day = state.get("signalDay") != day
    pos = state.get("position")
    state.update(checkedAt=stamp, quote=quote, signalDay=day, signal=side, status="observed")
    if pos:
        mark = bid if pos["side"] == 1 else ask
        elapsed = (day-pos["carryDay"])//DAY
        pos["carry"] += elapsed * .0003 * pos["qty"] * mark
        pos["carryDay"] = day
        stopped = pos["side"]*(mark-pos["stop"]) <= 0
        if stopped or (new_day and pos["side"] == exit_side):
            pnl = net_value(pos, mark, FEE, 0)
            state["cash"] += pnl
            state["closed"] += 1
            state["trades"].append(dict(**pos, exit=mark, exitQuote=quote, pnl=pnl,
                                        reason="stop" if stopped else "channel"))
            del state["position"]
    if allow_entries and new_day and side and not state.get("position"):
        if stamp-day >= WINDOW:
            state.update(status="entry_window_missed", lastMissedSignal=dict(day=day, side=side, observedAt=stamp))
        elif atr > 0 and state["cash"] > 0:
            entry = ask if side == 1 else bid
            stop = entry-side*2*atr
            risk = 2*atr+FEE*(entry+stop)
            qty = min(state["cash"]/entry, state["cash"]*.005/risk)
            state["position"] = dict(side=side, entry=entry, stop=stop, qty=qty,
                                     decisionAt=decision, signalDay=day, entryQuote=quote,
                                     carryDay=day, carry=0.)
    pos = state.get("position")
    state["openNet"] = net_value(pos, bid if pos["side"] == 1 else ask, FEE, 0) if pos else 0.


def observe(old, get_book, *, allow_entries=True):
    now = int(time.time()*1000)
    state = deepcopy(old) if old else dict(start=(now+DAY-1)//DAY*DAY, cash=1000.,
                                           closed=0, trades=[], openNet=0.)
    day = now//DAY*DAY
    if not allow_entries and not state.get("position"):
        state.update(status="archived")
        return state
    if day < state["start"]:
        state.update(status="scheduled", checkedAt=now)
        return state
    original = deepcopy(state)
    try:
        if state.get("signalDay") != day:
            bars = candles(day-WARMUP*DAY, day)
            history = [bars[t] for t in range(day-WARMUP*DAY, day, DAY)]
            if any(not (0 < l <= min(o,c) <= max(o,c) <= h and isfinite(h)) for o,h,l,c in history):
                raise ValueError("invalid daily candle")
            state["levels"] = channel_signal(history)
        decision = int(time.time()*1000)
        for attempt in range(3):
            try:
                quote = get_book("BTC-USDT-SWAP", decision)
                break
            except ValueError:
                if attempt == 2:
                    raise
                time.sleep(.3)
        apply(state, day, state["levels"], quote, decision, allow_entries=allow_entries)
        return state
    except (ValueError, KeyError, IndexError, RuntimeError, OSError) as exc:
        original.update(status="unavailable", lastAttempt=now, error=type(exc).__name__)
        return original
