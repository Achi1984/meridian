"""Prospective paired eight-week BTC MACD book-quote experiment. No orders."""
from decimal import Decimal
import json
import math
import os
import subprocess
import time

from macd_cross_paper import _rows_by_time
from macd_cross_replay import WARMUP
from paper_dashboard_git import api, blob, commit_files
from publish_macd_forward import snapshot
from short_radar import book
from volume_replay import BAR, DAY_FEE, DAY_NOTIONAL, IMPACT, history

STATE = "btc-macd-trend-state.json"
REPORT = "btc-macd-trend-paper.json"
STUDY = "btc-macd-4h-trend-v1"
HOUR = 4 * BAR
DURATION = 56 * 24 * HOUR
THRESHOLD = .0026


def clock():
    return int(time.time() * 1000)


def feed(state, candle):
    last = candle[4]
    fast, slow, signal = state.get("ema", (last, last, 0.))
    previous = fast - slow - signal
    fast += (last - fast) * 2 / 13
    slow += (last - slow) * 2 / 27
    signal += (fast - slow - signal) * 2 / 10
    state["ema"] = [fast, slow, signal]
    # Four closed hourly candles plus up to three later quarters.
    state["tail"] = (state["tail"] + [candle])[-19:]
    difference = fast - slow - signal
    return 1 if previous <= 0 < difference else -1 if previous >= 0 > difference else 0


def regime(tail, close, side):
    end = close // HOUR * HOUR
    rows = [r for r in tail if end - 4*HOUR <= r[0] < end]
    if [r[0] for r in rows] != list(range(end - 4*HOUR, end, BAR)):
        raise ValueError("incomplete four-hour trend")
    opening = Decimal(str(rows[0][1]))
    change = (Decimal(str(rows[-1][4])) - opening) / opening
    return float(change), side * change > Decimal(str(THRESHOLD))


def net(side, entry, exit_quote, impact):
    entry_price = (entry["ask"] if side == 1 else entry["bid"]) * (1 + side*impact)
    exit_price = (exit_quote["bid"] if side == 1 else exit_quote["ask"]) * (1 - side*impact)
    return DAY_NOTIONAL / entry_price * (side*(exit_price-entry_price) - DAY_FEE*(entry_price+exit_price))


def settle(state, quote):
    event = state["openInterval"]
    if event is None:
        return
    # Preserve the frozen signal and both actual book receipts for funding
    # reconciliation and independent replay of each paired modeled interval.
    state["intervals"].append(dict(event, exit=quote))
    if quote is None or event["entry"] is None:
        state["unresolvedIntervals"] += 1
    else:
        normal = net(event["side"], event["entry"], quote, IMPACT)
        stress = net(event["side"], event["entry"], quote, 2*IMPACT)
        state["completedIntervals"] += 1
        state["controlNetBeforeFunding"] += normal
        state["controlStressNetBeforeFunding"] += stress
        if event["accepted"]:
            state["acceptedIntervals"] += 1
            state["filteredNetBeforeFunding"] += normal
            state["filteredStressNetBeforeFunding"] += stress
    state["openInterval"] = None


def fresh_quote(after, until):
    # Cached public books may briefly predate detection. Read again once.
    for _ in range(2):
        try:
            q = book("BTC-USDT-SWAP", after)
            if (after <= q["at"] <= q["observedAt"] < until and
                    q["observedAt"] - q["at"] <= 10000 and
                    all(math.isfinite(q[k]) for k in ("ask","bid")) and 0 < q["bid"] <= q["ask"]):
                return q
        except (OSError, ValueError, IndexError, KeyError):
            continue
    return None


def window_rows(start, end):
    rows = _rows_by_time(history("BTC", "15m", start, end))
    if sorted(rows) != list(range(start, end, BAR)):
        raise ValueError("missing confirmed BTC candle")
    return [rows[at] for at in sorted(rows)]


def update(state, boundary, *, allow_entries=True):
    if not allow_entries and (state is None or not state.get("openInterval")):
        if state is None or state.get("archiveStatus") == "archived":
            return None
        return dict(state, archiveStatus="archived")
    if state is None:
        warmup = window_rows(boundary-WARMUP*BAR, boundary)
        now = clock()
        if now // BAR * BAR != boundary:
            raise ValueError("admission crossed observation boundary")
        state = dict(study=STUDY, start=boundary+BAR, end=boundary+BAR+DURATION,
                     asOf=now, cursor=boundary, phase="collecting", tail=[], intervals=[], openInterval=None,
                     missedBars=0, observedBars=0, completedIntervals=0, unresolvedIntervals=0,
                     acceptedIntervals=0, controlNetBeforeFunding=0., filteredNetBeforeFunding=0.,
                     controlStressNetBeforeFunding=0., filteredStressNetBeforeFunding=0.)
        for candle in warmup:
            feed(state, candle)
        return state
    if state["study"] != STUDY or state["end"] != state["start"]+DURATION:
        raise ValueError("unsupported MACD trend cohort")
    if boundary < state["cursor"]:
        raise ValueError("observation clock moved backwards")
    if state["phase"] == "complete" or boundary == state["cursor"]:
        return None
    until = min(boundary, state["end"])
    for candle in window_rows(state["cursor"], until):
        close = candle[0] + BAR
        side = feed(state, candle)
        if candle[0] < state["start"]:
            continue
        decision_at = clock()
        timely = close <= decision_at < close+BAR and close == boundary
        state["observedBars" if timely else "missedBars"] += 1
        # A missed actual crossover censors its prior interval and starts an
        # unresolved interval. No historic price is substituted for a live book.
        if side or close == state["end"]:
            quote = fresh_quote(decision_at, close+BAR) if timely else None
            settle(state, quote)
            if allow_entries and side and close < state["end"]:
                change, accepted = regime(state["tail"], close, side)
                state["openInterval"] = dict(signalClose=close, side=side, trendFraction=change,
                                             accepted=accepted, entry=quote)
    if not allow_entries:
        state["archiveStatus"] = "exit_only" if state["openInterval"] else "archived"
    state["cursor"] = until
    state["asOf"] = clock()
    state["phase"] = "complete" if until == state["end"] else "collecting"
    return state


def report(state):
    result = {k:v for k,v in state.items() if k not in ("ema","tail","cursor","intervals")}
    result.update(observedExecutions=0, minimumCompletedIntervals=30, exposureUSDT=DAY_NOTIONAL,
                  feePerSide=DAY_FEE, adverseImpactPerSide=IMPACT, minTrendFraction=THRESHOLD,
                  basis="observed_top_of_book_modeled_execution_before_funding",
                  funding="not_measured", verdict="unavailable_before_funding",
                  terminalPolicy="first timely post-boundary public quote, otherwise unresolved")
    return result


def publish(repo, *, allow_entries=True):
    files = (STATE, REPORT)
    head, hashes = snapshot(repo, files)
    state = None
    if hashes:
        state = json.loads(blob(repo, hashes[STATE]))
        prior = json.loads(blob(repo, hashes[REPORT]))
        if prior != report(state):
            raise ValueError("MACD trend report/checkpoint mismatch")
    elif api(f"repos/{repo}/commits?sha={head}&path={STATE}&per_page=1"):
        raise ValueError("missing MACD trend checkpoint")
    state = update(state, clock()//BAR*BAR, allow_entries=allow_entries)
    if state is None:
        return "already published"
    data = {name:(json.dumps(value, allow_nan=False)+"\n").encode()
            for name,value in ((STATE,state),(REPORT,report(state)))}
    for attempt in range(5):
        try:
            return commit_files(repo, head, data, "Update BTC MACD four-hour trend comparison")
        except subprocess.CalledProcessError:
            latest, current = snapshot(repo, files)
            if latest == head or current != hashes or attempt == 4:
                raise
            head = latest


if __name__ == "__main__":
    print(publish(os.environ["GITHUB_REPOSITORY"], allow_entries=False))
