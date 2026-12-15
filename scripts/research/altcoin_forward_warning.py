"""Bounded observation-only sidecar for the six-coin pilot, committed with its evidence."""
from altcoin_early_warning import Bar, COINS, HOUR, STEP, classify, extract, millis

PROTOCOL = "six-coin-prepump-v1"


def pack(bar):
    return [bar.end, bar.open, bar.close, bar.volume, list(bar.market)]


def unpack(row):
    end, opening, closing, volume, market = row
    return Bar(end, opening, closing, volume, tuple(market))


def forward(report, previous, receipt):
    observed = millis(report["observedAt"])
    fresh = {"protocol": PROTOCOL, "observedMs": observed, "coins": {}}
    public = {"protocol": PROTOCOL, "mode": "observe_only", "observedAt": report["observedAt"],
              "availabilityClock": "introducing_git_commit_committedDate",
              "previousReceipt": None, "coins": {}}
    if previous and not previous.get("reset") and previous.get("protocol") != PROTOCOL:
        raise ValueError("unrecognized forward pilot state")
    previous = previous or {}
    previous_time = previous.get("observedMs")
    if receipt and previous_time is not None:
        public["previousReceipt"] = {"commit": receipt[0], "availableMs": receipt[1]}
    assets = {}
    for asset in report["assets"]:
        key = asset.get("id")
        if key in COINS:
            assets[key] = asset if key not in assets else None

    for coin in COINS:
        old = previous.get("coins", {}).get(coin, {})
        history = [unpack(row) for row in old.get("bars", [])]
        last_warning = old.get("lastWarningMs")
        # A previous sidecar with missing state might already contain a candidate.
        reset_hold = (previous_time + HOUR + 2 * STEP if previous.get("reset")
                      else observed + HOUR if not previous and receipt else 0)
        hold = old.get("unknownCooldownUntilMs", reset_hold)
        pending = old.get("pending")
        result = {}
        # Only a successfully published, sufficiently timely observation may enter history.
        # Missing metadata creates a gap. It never advances the warning cooldown.
        if pending:
            bar = unpack(pending)
            if receipt is None:
                result["previousStatus"] = "publication_time_unknown"
                if old.get("candidate"):
                    hold = max(hold, bar.end + 2 * STEP + HOUR)
            elif not (bar.end <= receipt[1] <= bar.end + 2 * STEP
                      and previous_time < receipt[1] + 1000):
                result["previousStatus"] = "publication_outside_window"
            else:
                if history and (bar.end != history[-1].end + STEP or bar.market != history[-1].market):
                    history = []
                history = (history + [bar])[-12:]
                if old.get("candidate"):
                    if receipt[1] >= hold and (last_warning is None or receipt[1] >= last_warning + HOUR):
                        result["previousStatus"] = "confirmed"
                        result["previousWarning"] = {"evidenceCommit": receipt[0],
                            "evidenceAvailableMs": receipt[1], "candleEndMs": bar.end,
                            "market": list(bar.market), "close": bar.close}
                        last_warning = receipt[1]
                    else:
                        result["previousStatus"] = "cooldown"

        bar = extract(assets.get(coin), observed, observed, coin)
        state = {"bars": [pack(b) for b in history], "lastWarningMs": last_warning,
                 "lastSeenEndMs": old.get("lastSeenEndMs", -1)}
        state["unknownCooldownUntilMs"] = hold
        result["baselineBars"] = len(history)
        if bar is None:
            result["status"] = "unavailable"
        elif bar.end <= state["lastSeenEndMs"]:
            result["status"] = "duplicate_or_old"
        else:
            state["lastSeenEndMs"] = bar.end
            state["pending"] = pack(bar)
            raw = classify(history + [bar])
            earliest = max(bar.end, hold, last_warning + HOUR if last_warning is not None else bar.end)
            state["candidate"] = raw is True and earliest <= bar.end + 2 * STEP
            if state["candidate"]:
                result.update(status="candidate", candleEndMs=bar.end, close=bar.close,
                              market=list(bar.market), earliestPublicationMs=earliest,
                              latestPublicationMs=bar.end + 2 * STEP)
            elif raw is True:
                result["status"] = "cooldown"
            else:
                result["status"] = "warming_up" if raw is None else "no_match"
        fresh["coins"][coin] = state
        public["coins"][coin] = result
    return fresh, public
