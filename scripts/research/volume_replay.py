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


def audit(end):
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
    return dict(start=start, end=end, hypotheses=candidates, method="Independent signal episodes, minute closes, 5 bp impact and 8 bp fees per side, before funding",
                worstBtcHour=min(downs, key=lambda w:w["btcChangePct"]) if downs else None,
                unknownWindows=sum(w["signal"]=="unknown" for w in windows),
                windows=windows, pairs=events)


if __name__ == "__main__":
    print(json.dumps(audit(int(time.time()*1000)//BAR*BAR), allow_nan=False))
