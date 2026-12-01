"""Forward-only BTC 15m MACD crossover paper comparison; places no orders."""
import argparse
from copy import deepcopy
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
    "entry": "confirmed close; model next eligible bar open after observation",
    "baseline": "buy and hold long from first forward bar open",
    "executionEvidence": "bar-open outcomes modeled only; quote fills not collected",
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
        "schemaVersion": 3,
        "mode": "forward",
        "forwardStart": forward_start,
        "forwardEnd": forward_start + FORWARD_BARS * BAR,
        "admissionEnd": observation_end,
        "admittedAt": observation_end if admitted_at is None else admitted_at,
        "lastObservedEnd": observation_end,
        "lastObservationAt": observation_end if admitted_at is None else admitted_at,
        "lastBarAt": observation_end - BAR,
        "signalObservations": [],
        "terminalReport": None,
        "rules": RULES,
        "bars": [warmup[stamp] for stamp in expected],
    }


def _validate_state(state):
    if (state.get("schemaVersion") != 3 or state.get("mode") != "forward" or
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
    if not isinstance(state.get("admittedAt"), int) or state["admittedAt"] < admission_end:
        raise ValueError("invalid admission observation time")
    observation_at = state.get("lastObservationAt")
    if (not isinstance(observation_at, int) or observation_at < observation_end or
            state["admittedAt"] > observation_at):
        raise ValueError("invalid observation time")
    if not isinstance(state.get("signalObservations"), list):
        raise ValueError("invalid signal observations")
    if state.get("terminalReport") is not None and not isinstance(state["terminalReport"], dict):
        raise ValueError("invalid terminal report")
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
    seen_signals = set()
    for event in state["signalObservations"]:
        close_at = event.get("signalCloseAt")
        observed_at = event.get("observedAt")
        eligible_at = event.get("eligibleBarAt")
        if (event.get("side") not in (-1, 1) or not isinstance(close_at, int) or
                not isinstance(observed_at, int) or not isinstance(eligible_at, int) or
                close_at < admission_end or close_at > observation_end or
                observed_at < close_at or observed_at > state["lastObservationAt"] or
                eligible_at != max(forward_start, (observed_at // BAR + 1) * BAR) or
                eligible_at >= state["forwardEnd"] or close_at in seen_signals):
            raise ValueError("invalid signal observation")
        seen_signals.add(close_at)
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
    signals = {
        event["eligibleBarAt"]: event
        for event in state["signalObservations"]
        if forward_start <= event["eligibleBarAt"] < state["forwardEnd"]
    }

    trades = []
    position = None
    long_trades = short_trades = 0
    for stamp, opening, _, _, _ in forward_bars:
        event = signals.get(stamp)
        side = event["side"] if event else 0
        if side and (position is None or position["side"] != side):
            if position:
                valuation = _valuation(position, opening)
                trades.append(dict(
                    side=position["side"], entryAt=position["entryAt"], exitAt=stamp,
                    signalCloseAt=position["signalCloseAt"],
                    signalObservedAt=position["signalObservedAt"],
                    reason="crossover", grossPnl=valuation["grossPnl"],
                    impactPnl=valuation["impactPnl"], fees=valuation["fees"],
                    netPnl=valuation["netPnl"],
                    pnlBasis="modeled_bar_open",
                ))
            position = _position(side, opening, stamp)
            position["signalCloseAt"] = event["signalCloseAt"]
            position["signalObservedAt"] = event["observedAt"]
            if side == 1:
                long_trades += 1
            else:
                short_trades += 1

    realized = {
        key: sum(trade[key] for trade in trades)
        for key in ("grossPnl", "impactPnl", "fees", "netPnl")
    }
    if position and forward_bars:
        mark = _valuation(position, forward_bars[-1][4])
    else:
        mark = dict(grossPnl=0.0, impactPnl=0.0, fees=0.0, netPnl=0.0)
    pending = [
        event for event in state["signalObservations"]
        if event["eligibleBarAt"] > (forward_bars[-1][0] if forward_bars else forward_start - BAR)
    ]
    crossover = dict(
        pnlBasis="modeled_bar_open",
        barCount=len(forward_bars),
        signalCount=len(state["signalObservations"]),
        longSignals=sum(event["side"] == 1 for event in state["signalObservations"]),
        shortSignals=sum(event["side"] == -1 for event in state["signalObservations"]),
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
                 signalCloseAt=position["signalCloseAt"],
                 signalObservedAt=position["signalObservedAt"],
                 entryFill=position["entryFill"], quantity=position["quantity"],
                 estimatedExitFill=mark["exitFill"], pnlBasis="modeled_bar_open")
            if position else None
        ),
        trades=trades,
        pendingSignal=pending[0] if pending else None,
    )

    if forward_bars:
        first_open = forward_bars[0][1]
        baseline_position = _position(1, first_open, forward_start)
        baseline_mark = _valuation(baseline_position, forward_bars[-1][4])
        baseline = dict(
            pnlBasis="modeled_bar_open",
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
    else:
        baseline = dict(
            pnlBasis="modeled_bar_open",
            barCount=0,
            signalCount=0,
            longSignals=0,
            shortSignals=0,
            tradeCount=0,
            closedTradeCount=0,
            longTrades=0,
            shortTrades=0,
            grossPnl=0.0,
            impactPnl=0.0,
            fees=0.0,
            netPnl=0.0,
            realizedNetPnl=0.0,
            unrealizedNetPnl=0.0,
            estimatedOpenExitFees=0.0,
            openSide=0,
            exposure="long",
        )
    return {
        "modeled": {
            "basis": "bar_open_proxy_not_observed_execution",
            "crossover": crossover,
            "baseline": baseline,
        },
        "observed": {
            "basis": "quote_observations",
            "quoteCount": 0,
            "crossover": {"fillCount": 0, "netPnl": None, "pnlStatus": "unavailable"},
            "baseline": {"fillCount": 0, "netPnl": None, "pnlStatus": "unavailable"},
        },
    }


def _render(state, status, end_exclusive=None, missing_count=0, first_missing=None):
    observed_end = state["lastObservedEnd"]
    return {
        "mode": "forward",
        "ordersPlaced": False,
        "replayResultsIncluded": False,
        "status": status,
        "forwardStart": state["forwardStart"],
        "forwardEnd": state["forwardEnd"],
        "admittedAt": state["admittedAt"],
        "lastObservedEnd": observed_end,
        "lastObservationAt": state["lastObservationAt"],
        "endExclusive": observed_end if end_exclusive is None else end_exclusive,
        "processedEndExclusive": state["lastBarAt"] + BAR,
        "missingBarCount": missing_count,
        "firstMissingBar": first_missing,
        "rules": RULES,
        "comparison": _comparison(state),
    }


def advance(state, rows, end, observed_at=None):
    _validate_state(state)
    if end % BAR or end < state["lastObservedEnd"]:
        raise ValueError("invalid end boundary")
    actual_observation_at = max(end, state["lastObservationAt"]) if observed_at is None else observed_at
    if (not isinstance(actual_observation_at, int) or actual_observation_at < end or
            actual_observation_at < state["lastObservationAt"]):
        raise ValueError("observation time precedes the requested boundary")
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
    known_signals = {
        event["signalCloseAt"] for event in state["signalObservations"]
    }
    crossings = crossover_signals(state["bars"])
    for close_at, side in sorted(crossings.items()):
        if (close_at < state["admissionEnd"] or close_at > end or
                close_at in known_signals):
            continue
        signal_observed_at = close_at if observed_at is None else actual_observation_at
        eligible_at = max(
            state["forwardStart"],
            (signal_observed_at // BAR + 1) * BAR,
        )
        if eligible_at < state["forwardEnd"]:
            state["signalObservations"].append({
                "signalCloseAt": close_at,
                "side": side,
                "observedAt": signal_observed_at,
                "eligibleBarAt": eligible_at,
            })
            known_signals.add(close_at)
    state["lastAttemptedEnd"] = end
    state["lastObservedEnd"] = end
    state["lastObservationAt"] = actual_observation_at
    complete = state["lastBarAt"] + BAR >= state["forwardEnd"]
    status = ("blocked_missing_bar" if blocked_at is not None else
              "complete" if complete else "collecting")
    return _render(state, status, end, len(missing), blocked_at)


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
        if state.get("terminalReport") is not None:
            return deepcopy(state["terminalReport"])
        if state["lastBarAt"] + BAR >= state["forwardEnd"]:
            raise ValueError("completed MACD state is missing its terminal report")
        if end == state["lastObservedEnd"]:
            result = advance(state, {}, end, observed_at)
            save_state(path, state)
            return result
        if end < state["lastObservedEnd"]:
            raise ValueError("observation boundary moved backwards")
        if end > state["lastObservedEnd"] + BAR:
            state["stoppedStatus"] = "missed_observation_window"
            state["stoppedAt"] = end
            result = _render(state, state["stoppedStatus"])
            result["requestedEndExclusive"] = end
            state["terminalReport"] = deepcopy(result)
            save_state(path, state)
            return result
        first = state["lastBarAt"] + BAR
        rows = history("BTC", "15m", first, min(end, state["forwardEnd"]))
        receipt_at = int(time.time() * 1000)
    else:
        target_end = end
        state = None
        for _ in range(4):
            first = target_end - WARMUP * BAR
            warmup = history("BTC", "15m", first, target_end)
            receipt_at = int(time.time() * 1000)
            receipt_end = receipt_at // BAR * BAR
            if receipt_end == target_end:
                state = initialize(warmup, target_end, receipt_at)
                end = target_end
                break
            if receipt_end < target_end:
                break
            target_end = receipt_end
        if state is None:
            return {
                "mode": "forward",
                "ordersPlaced": False,
                "replayResultsIncluded": False,
                "status": "blocked_warmup_receipt_boundary",
                "requestedEndExclusive": observed_end,
                "receiptAt": receipt_at,
                "receiptBoundary": receipt_at // BAR * BAR,
                "comparison": {
                    "modeled": {
                        "basis": "bar_open_proxy_not_observed_execution",
                        "crossover": {"tradeCount": 0, "netPnl": None},
                        "baseline": {"tradeCount": 0, "netPnl": None},
                    },
                    "observed": {
                        "basis": "quote_observations",
                        "quoteCount": 0,
                        "crossover": {"fillCount": 0, "netPnl": None, "pnlStatus": "unavailable"},
                        "baseline": {"fillCount": 0, "netPnl": None, "pnlStatus": "unavailable"},
                    },
                },
            }
        rows = {}
    result = advance(state, rows, end, receipt_at)
    if result["status"] == "blocked_missing_bar":
        state["stoppedStatus"] = "blocked_missing_bar"
        state["stoppedAt"] = end
        result["status"] = state["stoppedStatus"]
    if result["status"] in ("complete", "blocked_missing_bar"):
        state["terminalReport"] = deepcopy(result)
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
