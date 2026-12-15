"""Seven-day OKX breadth event study. Times are UTC milliseconds; no orders."""
import json
import time
from math import isfinite

from short_radar import BAR, PANEL, DAY_FEE, DAY_NOTIONAL, apply_day_quote, pressure_from_bars, read

MINUTE = 60_000
IMPACT = 0.0005  # Assumed adverse execution adjustment on each side, beyond fees.


def history(coin, bar, start, end):
    data = {}
    cursor = end
    while cursor > start:
        rows = read("market/history-candles", instId=coin+"-USDT-SWAP",
                    bar=bar, after=cursor, limit=100)
        if not rows:
            break
        oldest = min(int(row[0]) for row in rows)
        if oldest >= cursor:
            raise ValueError("stalled candle pagination")
        for row in rows:
            at = int(row[0])
            if start <= at < end and row[-1] == "1":
                data[at] = row
        cursor = oldest
    return data


def observation(panel, close):
    moves, missing = {}, []
    for coin in PANEL:
        try:
            bars = [panel[coin][close-i*BAR] for i in range(84, 0, -1)]
            moves[coin] = pressure_from_bars(bars)
        except (KeyError, IndexError, ValueError):
            missing.append(coin)
    btc = moves.get("BTC", {})
    bulls = sum(moves[c]["buying"] for c in PANEL[1:] if c in moves)
    bears = sum(moves[c]["selling"] for c in PANEL[1:] if c in moves)
    signal = "neutral"
    if missing:
        signal = "unknown"
    elif btc["buying"] and bulls >= 4:
        signal = "long"
    elif btc["selling"] and bears >= 4:
        signal = "short"
    return dict(close=close, signal=signal, missing=missing, bulls=bulls, bears=bears,
                btcChangePct=btc.get("changePct"), btcVolumeMultiple=btc.get("volumeMultiple"))


def compare(side, close, end):
    # Fill proxy at the close of the first complete post-signal minute.
    last = min(close+241*MINUTE, end)
    bars = history("BTC", "1m", close, last)
    staged = {"closedCount": 0, "realizedBeforeFundingUSDT": 0}
    fixed = None
    result = dict(signalClose=close, side=side)
    sign = 1 if side == "long" else -1
    for at in range(close, last, MINUTE):
        if at not in bars:
            return dict(result, status="missingMinute", missingAt=at)
        mid = float(bars[at][4])
        if not isfinite(mid) or mid <= 0:
            return dict(result, status="invalidPrice")
        stamp = at+MINUTE
        quote = dict(bid=mid*(1-IMPACT), ask=mid*(1+IMPACT), observedAt=stamp)
        if not staged["closedCount"]:
            apply_day_quote(staged, side, close, quote)
        if at == close:
            entry = staged["position"]["entry"]
            result.update(entryAt=stamp, modeledEntry=entry)
            continue
        exit_price = quote["bid"] if sign == 1 else quote["ask"]
        move = sign*(exit_price/entry-1)
        if fixed is None and (move <= -0.01 or move >= 0.03 or stamp-result["entryAt"] >= 16*BAR):
            fixed = DAY_NOTIONAL/entry*(sign*(exit_price-entry)-DAY_FEE*(entry+exit_price))
        if fixed is not None and staged["closedCount"]:
            return dict(result, status="complete", fixedPnl=fixed,
                        stagedPnl=staged["realizedBeforeFundingUSDT"], fills=staged["trades"][0]["fills"])
    return dict(result, status="pending")


FORWARD_START = 1795996800000  # 2026-11-30 00:00 UTC, fixed before collecting forward events.


def candidate_side(window):
    if (window["signal"] != "neutral" or window["btcVolumeMultiple"] < 1.5
            or abs(window["btcChangePct"]) < 1.5):
        return None
    return "long" if window["btcChangePct"] > 0 else "short"


def lag_study(windows, baseline, end, prior):
    events = []
    base = {(event["signalClose"], event["side"]): event for event in baseline}
    forward = dict(prior.get("forwardEvents", {}))
    # Evaluate the first setup in an uninterrupted run of same-side candidates.
    for before, setup, confirm in zip(windows, windows[1:], windows[2:]):
        side = candidate_side(setup)
        if not side or before["signal"] == "unknown" or candidate_side(before) == side:
            continue
        t = confirm["close"]
        event = dict(setupClose=setup["close"], signalClose=t, side=side)
        if confirm["missing"]:
            event["status"] = "missingConfirmation"
        elif (confirm["bulls" if side == "long" else "bears"] < 4 or
              confirm["btcChangePct"] * (1 if side == "long" else -1) <= 0):
            event["status"] = "unconfirmed"
        elif (t, side) in base:
            event["status"] = "sameBaselineEntry"
        elif t-windows[0]["close"] < 16*BAR:
            event["status"] = "insufficientPriorCoverage"
        else:
            # A baseline leg may already hold BTC. Use the staged leg's last fill.
            recent = [b for b in baseline if t-16*BAR <= b["signalClose"] < t]
            if any(b["status"] != "complete" or b["fills"][-1]["at"] > t for b in recent):
                event["status"] = "baselineExposureOrUnknown"
            elif any(w["missing"] for w in windows if t-16*BAR <= w["close"] < t):
                event["status"] = "insufficientPriorCoverage"
            else:
                event.update(compare(side, t, end), incremental=True)
        events.append(event)
        if setup["close"] >= FORWARD_START:
            key = str(setup["close"]) + "-" + side
            if key not in forward or forward[key]["status"] in (
                    "pending", "missingMinute", "invalidPrice", "insufficientPriorCoverage",
                    "baselineExposureOrUnknown", "missingConfirmation"):
                # Left-edge uncertainty must never overwrite a better observation.
                if key not in forward or event["status"] != "insufficientPriorCoverage":
                    forward[key] = event
    # Primary endpoint: first 30 non-overlapping staged outcomes vs skipping (zero).
    sample = []
    busy_until = 0
    for event in sorted(forward.values(), key=lambda e: e["signalClose"]):
        if not event.get("incremental") or event["signalClose"] < busy_until:
            continue
        if event["status"] != "complete":
            break
        sample.append(event)
        busy_until = event["fills"][-1]["at"]
        if len(sample) == 30:
            break
    pnl = sum(e["stagedPnl"] for e in sample)
    verdict = "collecting" if len(sample) < 30 else ("reject" if pnl <= 0 else "furtherValidation")
    return dict(version=1, forwardStart=FORWARD_START, events=events, forwardEvents=forward,
                primary=dict(target=30, count=len(sample), stagedPnlBeforeFunding=pnl, verdict=verdict))


def staged_attribution(events):
    """Decompose observed fills, keeping the original quantity and exit decisions fixed."""
    gross = fees = impact = net = 0.0
    completed = first_target = second_target = early_stops = 0
    for event in events:
        if event["status"] != "complete":
            continue
        completed += 1
        entry = event["modeledEntry"]
        sign = 1 if event["side"] == "long" else -1
        mid_entry = entry / (1 + sign*IMPACT)
        fills = event["fills"]
        first_target += any(f["reason"] == "tp1" for f in fills)
        second_target += any(f["reason"] == "tp2" for f in fills)
        early_stops += fills[0]["reason"] == "stop" and fills[0]["at"]-event["entryAt"] <= BAR
        for fill in fills:
            quantity = DAY_NOTIONAL / entry * fill["fraction"]
            exit_price = fill["price"]
            mid_exit = exit_price / (1 - sign*IMPACT)
            mid_pnl = quantity * sign * (mid_exit-mid_entry)
            gross += mid_pnl
            impact += mid_pnl - quantity * sign * (exit_price-entry)
            fees += quantity * DAY_FEE * (entry+exit_price)
        net += event["stagedPnl"]
    if abs(gross-impact-fees-net) > 1e-7 * max(1, completed):
        raise ValueError("staged attribution disagrees with fill ledger")
    return dict(completed=completed, grossAtMinuteCloses=gross, modeledFees=fees,
                modeledImpact=impact, netBeforeFunding=net, reachedTP1=first_target,
                reachedTP2=second_target, stoppedBeforeTP1Within15m=early_stops)


def audit(end, prior=None):
    start = end-7*96*BAR
    panel = {c:history(c, "15m", start-85*BAR, end) for c in PANEL}
    windows, events = [], []
    previous = observation(panel, start-BAR)["signal"]
    for close in range(start, end+1, BAR):
        obs = observation(panel, close)
        windows.append(obs)
        if obs["signal"] in ("short", "long") and previous not in ("unknown", obs["signal"]):
            events.append(compare(obs["signal"], close, end))
        previous = obs["signal"]
    downs = [w for w in windows if w["btcChangePct"] is not None]
    # Research queue only. Counts describe observations, not independent trades.
    price_only = [w for w in downs if not w["missing"] and abs(w["btcChangePct"]) >= 1.5 and w["btcVolumeMultiple"] < 1.5]
    thin = [w for w in downs if not w["missing"] and abs(w["btcChangePct"]) >= 1.5 and w["btcVolumeMultiple"] >= 1.5 and w["signal"] == "neutral"]
    candidates = [dict(hypothesis=name, qualifyingWindows=len(group), status="untested")
                  for name, group in (("Delayed volume confirmation", price_only),
                                      ("Altcoin breadth follows BTC with a lag", thin)) if group]
    return dict(start=start, end=end, stagedAttribution=staged_attribution(events), delayedBreadth=lag_study(windows, events, end, prior or {}), hypotheses=candidates, method="Independent signal episodes, minute closes, 5 bp impact and 8 bp fees per side, before funding",
                worstBtcHour=min(downs, key=lambda w:w["btcChangePct"]) if downs else None,
                unknownWindows=sum(w["signal"]=="unknown" for w in windows),
                windows=windows, pairs=events)


if __name__ == "__main__":
    from pathlib import Path
    path = Path("previous-volume-replay.json")
    previous = json.loads(path.read_text()).get("delayedBreadth", {}) if path.exists() else {}
    print(json.dumps(audit(int(time.time()*1000)//BAR*BAR, previous), allow_nan=False))
