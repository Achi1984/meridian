"""Forward-only BTC 15m MACD crossover paper comparison; places no orders."""
import argparse
import json
import os
import tempfile
import time
from math import isfinite
from pathlib import Path

from macd_cross_replay import WARMUP, crossover_signals
from volume_replay import BAR, DAY_FEE, DAY_NOTIONAL, IMPACT, history

FORWARD_BARS = 7 * 96
RULES = {
    "bar": "BTC 15m",
    "macd": {"fast": 12, "slow": 26, "signal": 9},
    "entry": "confirmed close; execute at following bar open",
    "baseline": "buy and hold long from first forward bar open",
    "forwardBars": FORWARD_BARS,
    "exposureUSDT": DAY_NOTIONAL,
    "feeRatePerSide": DAY_FEE,
    "impactRatePerSide": IMPACT,
    "funding": "excluded",
}


def _candle(row):
    if len(row) < 5:
        raise ValueError("candle requires timestamp and OHLC")
    stamp = int(row[0])
    opening, high, low, close = map(float, row[1:5])
    if (not all(map(isfinite, (opening, high, low, close))) or
            not 0 < low <= min(opening, close) <= max(opening, close) <= high):
        raise ValueError("invalid candle")
    if stamp % BAR:
        raise ValueError("unaligned candle")
    return [stamp, opening, high, low, close]


def _rows_by_time(rows):
    result = {}
    source = rows.items() if hasattr(rows, "items") else ((None, row) for row in rows)
    for key, row in source:
        candle = _candle(row)
        if key is not None and int(key) != candle[0]:
            raise ValueError("candle timestamp mismatch")
        if candle[0] in result:
            raise ValueError("duplicate candle")
        result[candle[0]] = candle
    return result


def initialize(warmup_rows, observation_end, admitted_at=None):
    if observation_end % BAR:
        raise ValueError("observation end must be a 15m boundary")
    forward_start = observation_end + BAR
    first = observation_end - WARMUP * BAR
    warmup = _rows_by_time(warmup_rows)
    expected = list(range(first, observation_end, BAR))
    missing = [stamp for stamp in expected if stamp not in warmup]
    if missing or len(warmup) != WARMUP:
        raise ValueError("complete contiguous MACD warmup required")
    return {
        "schemaVersion": 2,
        "mode": "forward",
        "forwardStart": forward_start,
        "forwardEnd": forward_start + FORWARD_BARS * BAR,
        "admissionEnd": observation_end,
        "admittedAt": observation_end if admitted_at is None else admitted_at,
        "lastObservedEnd": observation_end,
        "lastBarAt": observation_end - BAR,
        "rules": RULES,
        "bars": [warmup[stamp] for stamp in expected],
    }


def _validate_state(state):
    if (state.get("schemaVersion") != 2 or state.get("mode") != "forward" or
            state.get("rules") != RULES or not isinstance(state.get("bars"), list)):
        raise ValueError("unsupported MACD paper state")
    forward_start = state.get("forwardStart")
    if (not isinstance(forward_start, int) or forward_start % BAR or
            state.get("forwardEnd") != forward_start + FORWARD_BARS * BAR):
        raise ValueError("invalid forward start")
    observation_end = state.get("lastObservedEnd")
    admission_end = state.get("admissionEnd")
    if (not isinstance(observation_end, int) or observation_end % BAR or
            not isinstance(admission_end, int) or admission_end % BAR or
            forward_start != admission_end + BAR or observation_end < admission_end):
        raise ValueError("invalid observation boundary")
    if not isinstance(state.get("admittedAt"), int) or not (
            admission_end <= state["admittedAt"] < admission_end + BAR):
        raise ValueError("invalid admission observation time")
    bars = [_candle(row) for row in state["bars"]]
    if len(bars) < WARMUP or bars[0][0] != admission_end - WARMUP * BAR:
        raise ValueError("invalid MACD paper warmup")
    if len(bars) > WARMUP + FORWARD_BARS + 1 or bars[-1][0] >= state["forwardEnd"]:
        raise ValueError("MACD paper window exceeded")
    if any(current[0] != previous[0] + BAR for previous, current in zip(bars, bars[1:])):
        raise ValueError("non-contiguous MACD paper state")
    if state.get("lastBarAt") != bars[-1][0] or bars[-1][0] < admission_end - BAR:
        raise ValueError("MACD paper cursor mismatch")
    if observation_end < bars[-1][0] + BAR:
        raise ValueError("observation cursor mismatch")
    state["bars"] = bars


def _position(side, opening, stamp):
    entry_fill = opening * (1 + side * IMPACT)
    return {
        "side": side,
        "entryAt": stamp,
        "entryMid": opening,
        "entryFill": entry_fill,
        "quantity": DAY_NOTIONAL / entry_fill,
    }


def _valuation(position, raw_exit):
    side = position["side"]
    exit_fill = raw_exit * (1 - side * IMPACT)
    quantity = position["quantity"]
    gross = quantity * side * (raw_exit - position["entryMid"])
    fees = quantity * DAY_FEE * (position["entryFill"] + exit_fill)
    net = quantity * side * (exit_fill - position["entryFill"]) - fees
    return {
        "grossPnl": gross,
        "impactPnl": net - gross + fees,
        "fees": fees,
        "netPnl": net,
        "exitFill": exit_fill,
    }


def _comparison(state):
    forward_start = state["forwardStart"]
    all_bars = state["bars"]
    forward_bars = [bar for bar in all_bars if bar[0] >= forward_start]
    if not forward_bars:
        empty = dict(barCount=0, signalCount=0, longSignals=0, shortSignals=0,
                     tradeCount=0, closedTradeCount=0, longTrades=0, shortTrades=0,
                     grossPnl=0.0, impactPnl=0.0, fees=0.0, netPnl=0.0,
                     realizedNetPnl=0.0, unrealizedNetPnl=0.0, openSide=0,
                     openPosition=None, estimatedOpenExitFees=0.0)
        return dict(crossover=dict(empty), baseline=dict(empty, exposure="long"))

    crossings = crossover_signals(all_bars)
    forward_end = forward_bars[-1][0] + BAR
    signals = {
        stamp: side for stamp, side in crossings.items()
        if forward_start <= stamp <= forward_end
    }
    long_signals = sum(side == 1 for side in signals.values())
    short_signals = sum(side == -1 for side in signals.values())

    trades = []
    position = None
    long_trades = short_trades = 0
    for stamp, opening, _, _, _ in forward_bars:
        side = signals.get(stamp)
        if side and (position is None or position["side"] != side):
            if position:
                valuation = _valuation(position, opening)
                trades.append(dict(
                    side=position["side"], entryAt=position["entryAt"], exitAt=stamp,
                    signalCloseAt=position["signalCloseAt"],
                    reason="crossover", grossPnl=valuation["grossPnl"],
                    impactPnl=valuation["impactPnl"], fees=valuation["fees"],
                    netPnl=valuation["netPnl"],
                ))
            position = _position(side, opening, stamp)
            position["signalCloseAt"] = stamp
            if side == 1:
                long_trades += 1
            else:
                short_trades += 1

    realized = {
        key: sum(trade[key] for trade in trades)
        for key in ("grossPnl", "impactPnl", "fees", "netPnl")
    }
    if position:
        mark = _valuation(position, forward_bars[-1][4])
    else:
        mark = dict(grossPnl=0.0, impactPnl=0.0, fees=0.0, netPnl=0.0)
    crossover = dict(
        barCount=len(forward_bars),
        signalCount=long_signals + short_signals,
        longSignals=long_signals,
        shortSignals=short_signals,
        tradeCount=long_trades + short_trades,
        closedTradeCount=len(trades),
        longTrades=long_trades,
        shortTrades=short_trades,
        grossPnl=realized["grossPnl"] + mark["grossPnl"],
        impactPnl=realized["impactPnl"] + mark["impactPnl"],
        fees=realized["fees"] + mark["fees"],
        netPnl=realized["netPnl"] + mark["netPnl"],
        realizedNetPnl=realized["netPnl"],
        unrealizedNetPnl=mark["netPnl"],
        estimatedOpenExitFees=(
            position["quantity"] * DAY_FEE * mark["exitFill"] if position else 0.0
        ),
        openSide=position["side"] if position else 0,
        openPosition=(
            dict(side=position["side"], entryAt=position["entryAt"],
                 entryFill=position["entryFill"], quantity=position["quantity"],
                 estimatedExitFill=mark["exitFill"])
            if position else None
        ),
        trades=trades,
        pendingSignal=signals.get(forward_end),
    )

    first_open = forward_bars[0][1]
    baseline_position = _position(1, first_open, forward_start)
    baseline_mark = _valuation(baseline_position, forward_bars[-1][4])
    baseline = dict(
        barCount=len(forward_bars),
        signalCount=0,
        longSignals=0,
        shortSignals=0,
        tradeCount=1,
        closedTradeCount=0,
        longTrades=1,
        shortTrades=0,
        grossPnl=baseline_mark["grossPnl"],
        impactPnl=baseline_mark["impactPnl"],
        fees=baseline_mark["fees"],
        netPnl=baseline_mark["netPnl"],
        realizedNetPnl=0.0,
        unrealizedNetPnl=baseline_mark["netPnl"],
        estimatedOpenExitFees=baseline_position["quantity"] * DAY_FEE * baseline_mark["exitFill"],
        openSide=1,
        exposure="long",
    )
    return dict(crossover=crossover, baseline=baseline)


def advance(state, rows, end):
    _validate_state(state)
    if end % BAR or end < state["lastObservedEnd"]:
        raise ValueError("invalid end boundary")
    end = min(end, state["forwardEnd"])
    normalized = _rows_by_time(rows)
    expected = list(range(state["lastBarAt"] + BAR, end, BAR))
    missing = [stamp for stamp in expected if stamp not in normalized]
    blocked_at = missing[0] if missing else None
    for stamp in expected:
        if stamp not in normalized:
            break
        state["bars"].append(normalized[stamp])
        state["lastBarAt"] = stamp
    state["lastAttemptedEnd"] = end
    state["lastObservedEnd"] = end
    comparison = _comparison(state)
    complete = state["lastBarAt"] + BAR >= state["forwardEnd"]
    return {
        "mode": "forward",
        "ordersPlaced": False,
        "replayResultsIncluded": False,
        "status": ("blocked_missing_bar" if blocked_at is not None else
                   "complete" if complete else "collecting"),
        "forwardStart": state["forwardStart"],
        "forwardEnd": state["forwardEnd"],
        "admittedAt": state["admittedAt"],
        "lastObservedEnd": state["lastObservedEnd"],
        "endExclusive": end,
        "processedEndExclusive": state["lastBarAt"] + BAR,
        "missingBarCount": len(missing),
        "firstMissingBar": blocked_at,
        "rules": RULES,
        "comparison": comparison,
    }


def load_state(path):
    with path.open() as source:
        state = json.load(source)
    _validate_state(state)
    return state


def save_state(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=path.parent, delete=False) as target:
            temporary = Path(target.name)
            json.dump(state, target, allow_nan=False)
            target.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def run(path, end):
    observed_at = int(time.time() * 1000)
    observed_end = observed_at // BAR * BAR
    if end != observed_end:
        raise ValueError("forward paper requires the current observation boundary; use replay for history")
    if path.exists():
        state = load_state(path)
        if state.get("stoppedStatus"):
            result = advance(state, {}, state["lastObservedEnd"])
            result["status"] = state["stoppedStatus"]
            return result
        if state["lastBarAt"] + BAR >= state["forwardEnd"]:
            return advance(state, {}, state["lastObservedEnd"])
        if end == state["lastObservedEnd"]:
            return advance(state, {}, end)
        if end < state["lastObservedEnd"]:
            raise ValueError("observation boundary moved backwards")
        if end > state["lastObservedEnd"] + BAR:
            state["stoppedStatus"] = "missed_observation_window"
            state["stoppedAt"] = end
            result = advance(state, {}, state["lastObservedEnd"])
            result["status"] = state["stoppedStatus"]
            save_state(path, state)
            return result
        first = state["lastBarAt"] + BAR
        rows = history("BTC", "15m", first, min(end, state["forwardEnd"]))
    else:
        first = end - WARMUP * BAR
        warmup = history("BTC", "15m", first, end)
        state = initialize(warmup, end, observed_at)
        rows = {}
    result = advance(state, rows, end)
    if result["status"] == "blocked_missing_bar":
        state["stoppedStatus"] = "blocked_missing_bar"
        state["stoppedAt"] = end
    save_state(path, state)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=Path("btc-macd-crossover-forward.json"))
    parser.add_argument("--end-ms", type=int, default=int(time.time() * 1000) // BAR * BAR)
    args = parser.parse_args()
    if args.end_ms % BAR or args.end_ms > int(time.time() * 1000):
        parser.error("end must be a completed quarter-hour boundary")
    print(json.dumps(run(args.state, args.end_ms), allow_nan=False))
