"""BTC Fear & Greed < 10 episodes: paired 7/30-day forward paper longs.

Replaces the Cubrik "BTC Fear <10" agent, whose relayed inputs went stale.
Everything is recomputed from dated public sources on each run, so there is no
carried state to lose. Missing prices or funding leave a cohort pending; nothing
is estimated.

Rules (unchanged from the Cubrik agent): an episode starts on UTC day D when the
index of D-1 is >= 10 and the index of D is < 10, with D after the activation day
2026-12-11 (the episode already running at activation is excluded). Each episode
opens two hypothetical Binance USD-M BTCUSDT longs, 100 USDT notional each, 1x,
at the 04:00 UTC 1h open of D, closed at the 04:00 UTC open 7 and 30 calendar
days later. No stop or target. 0.05% adverse slippage and 0.08% fee on executed
notional per side; positive funding debits longs on marked notional.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import urllib.request

ACTIVATION = "2026-12-11"
THRESHOLD = 10
NOTIONAL = 100.0
SLIPPAGE = 0.0005
FEE = 0.0008
HOLDS = (7, 30)
HOUR = 3_600_000
FNG_URL = "https://api.alternative.me/fng/?limit=120&format=json"
FAPI = "https://fapi.binance.com/fapi/v1"


def fetch_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "meridian-paper"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def day(stamp_s):
    return datetime.fromtimestamp(int(stamp_s), timezone.utc).strftime("%Y-%m-%d")


def at_four(date, plus_days=0):
    base = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return int((base + timedelta(days=plus_days, hours=4)).timestamp() * 1000)


def index_by_day(rows):
    values = {}
    for row in rows:
        d, v = day(row["timestamp"]), int(row["value"])
        if values.get(d, v) != v:
            raise ValueError(f"Conflicting index values for {d}")
        values[d] = v
    return values


def episodes(values):
    starts = []
    for d in sorted(values):
        prior = (datetime.strptime(d, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
        if d > ACTIVATION and prior in values and values[prior] >= THRESHOLD > values[d]:
            starts.append(d)
    return starts


def settle(entry_open, exit_open, funding):
    """funding: list of (time_ms, rate, mark) strictly after entry, up to and incl. exit."""
    entry = entry_open * (1 + SLIPPAGE)
    exit_ = exit_open * (1 - SLIPPAGE)
    qty = NOTIONAL / entry
    gross = qty * (exit_ - entry)
    fees = FEE * qty * (entry + exit_)
    slippage = qty * (entry_open - entry) + qty * (exit_ - exit_open)
    funding_paid = sum(rate * mark * qty for _, rate, mark in funding)
    net = gross - fees - funding_paid
    return dict(entryFill=entry, exitFill=exit_, quantity=qty, gross=gross, fees=fees,
                slippage=slippage, fundingPaid=funding_paid, net=net, netPct=net / NOTIONAL * 100)


def evaluate(values, now_ms, open_at, funding_between):
    """open_at(ms) -> 1h open or None; funding_between(a, b) -> list or None."""
    cohorts = []
    for start in episodes(values):
        entry_ms = at_four(start)
        for hold in HOLDS:
            exit_ms = at_four(start, hold)
            item = dict(episodeStart=start, holdDays=hold,
                        entryUTC=datetime.fromtimestamp(entry_ms / 1000, timezone.utc).isoformat(),
                        exitUTC=datetime.fromtimestamp(exit_ms / 1000, timezone.utc).isoformat())
            if now_ms < entry_ms + HOUR:
                item["status"] = "awaiting entry"
            elif now_ms < exit_ms + HOUR:
                price = open_at(entry_ms)
                item.update(status="open" if price else "pending entry price", entryOpen=price)
            else:
                entry_open, exit_open = open_at(entry_ms), open_at(exit_ms)
                funding = funding_between(entry_ms, exit_ms)
                if not entry_open or not exit_open or funding is None:
                    item["status"] = "pending data"
                else:
                    item.update(status="closed", entryOpen=entry_open, exitOpen=exit_open,
                                **settle(entry_open, exit_open, funding))
            cohorts.append(item)
    return cohorts


def binance_open(ms):
    try:
        rows = fetch_json(f"{FAPI}/klines?symbol=BTCUSDT&interval=1h&startTime={ms}&limit=1")
    except Exception:
        return None
    if not rows or int(rows[0][0]) != ms:
        return None
    value = float(rows[0][1])
    return value if math.isfinite(value) and value > 0 else None


def binance_funding(a, b):
    try:
        rows = fetch_json(f"{FAPI}/fundingRate?symbol=BTCUSDT&startTime={a+1}&endTime={b}&limit=1000")
    except Exception:
        return None
    return [(int(r["fundingTime"]), float(r["fundingRate"]), float(r["markPrice"])) for r in rows]


def report(now_ms, values, cohorts):
    today = day(now_ms // 1000)
    latest = max(values) if values else None
    return dict(schema=1, generatedUTC=datetime.fromtimestamp(now_ms / 1000, timezone.utc).isoformat(),
                activation=ACTIVATION, rules=dict(threshold=THRESHOLD, notional=NOTIONAL,
                slippage=SLIPPAGE, fee=FEE, holdDays=list(HOLDS), entry="04:00 UTC 1h open"),
                indexLatestDay=latest, indexFresh=latest == today,
                index=[[d, values[d]] for d in sorted(values)[-14:]],
                episodes=episodes(values), cohorts=cohorts,
                closedNet=sum(c["net"] for c in cohorts if c["status"] == "closed"),
                ordersPlaced=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    vals = index_by_day(fetch_json(FNG_URL)["data"])
    result = report(now, vals, evaluate(vals, now, binance_open, binance_funding))
    args.output.write_text(json.dumps(result, allow_nan=False, indent=1) + "\n")
    print(f"index {result['indexLatestDay']} fresh={result['indexFresh']} "
          f"episodes={len(result['episodes'])} cohorts={len(result['cohorts'])}")
