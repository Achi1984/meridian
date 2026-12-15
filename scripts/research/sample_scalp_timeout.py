"""One prospective public book for a newly observed breakout's 10m timeout."""
import json
import os
import time
from math import isfinite
from pathlib import Path

import publish_btc_scalp as publisher
from btc_scalp_paper import M, QUOTE_OBSERVATION_LIMIT, TARGETED_EXIT, observed_quote, quote_round_trip_comparison
from short_radar import book


def follow_up(repo, entry, deadline):
    if entry is None:
        return "no new timely breakout"
    initial = json.loads(publisher.OUTPUT.read_bytes())
    audit = initial["quoteAudit"]
    close = entry["signalClose"]
    side = entry["side"]
    observations = audit["observations"]
    if (type(close) is not int or close % M or type(side) is not int or side not in (-1, 1)
            or close < audit["prospectiveStart"] or entry != audit.get("last")
            or observed_quote(observations, close, side) != entry):
        return "entry receipt not admitted"

    target = close + 10*M
    latest = target + 10_000
    if observed_quote(observations, target, exit_for=close):
        return "timeout already sampled"
    now = int(time.time()*1000)
    if now < entry["observedAt"] or now > latest or latest > deadline:
        return "outside observation or job window"
    delay = target + 750 - now
    if delay > 0:
        time.sleep(delay / 1000)
    if not target < int(time.time()*1000) <= latest:
        return "missed timeout window"
    try:
        # Both the venue timestamp and local receipt must follow the timeout.
        quote = book("BTC-USDT-SWAP", target+1)
    except (KeyError, IndexError, ValueError, OSError, RuntimeError) as error:
        return "timeout book unavailable: " + type(error).__name__
    if not (target < quote["at"] <= quote["observedAt"] <= latest
            and isfinite(quote["bid"]) and isfinite(quote["ask"]) and 0 < quote["bid"] <= quote["ask"]):
        return "no timely post-timeout book"

    # Preserve the journal that exists at receipt. Never rerun or advance the replay.
    publisher.restore(repo)
    updated = json.loads(publisher.PRIOR.read_bytes())
    current = updated["quoteAudit"]
    rows = current["observations"]
    if (updated["start"] != initial["start"]
            or current["prospectiveStart"] != audit["prospectiveStart"] or entry not in rows):
        return "entry no longer matches the durable cohort"
    if observed_quote(rows, target, exit_for=close):
        return "timeout already sampled"
    sample = dict(signalClose=target, timely=True, source=TARGETED_EXIT, forSignalClose=close, **quote)
    current["observations"] = (rows + [sample])[-QUOTE_OBSERVATION_LIMIT:]
    current["roundTripComparison"] = quote_round_trip_comparison(updated)
    publisher.OUTPUT.write_text(json.dumps(updated, allow_nan=False) + "\n")
    return publisher.publish(repo)


if __name__ == "__main__":
    receipt = json.loads(Path(os.environ["SCALP_ENTRY_RECEIPT"]).read_bytes())
    print(follow_up(os.environ["GITHUB_REPOSITORY"], receipt, int(os.environ["SCALP_EXIT_DEADLINE_MS"])))
