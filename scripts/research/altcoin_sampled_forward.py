"""Prospective observation-only assessment of the rotating lower-rank sample."""
from altcoin_sampled_history import (
    EXCLUDED_IDS,
    HOUR,
    STEP,
    classify,
    coverage,
    extract,
    millis,
    state_bars,
    valid_rank,
)

PROTOCOL = "sampled-first-sample-v1"
MAX_SEEN = 256
MAX_COOLDOWNS = 256
MAX_AGE = 2 * STEP
MAX_KEY_LENGTH = 256


def rank_band(rank):
    if 101 <= rank <= 500:
        return "101-500"
    if 501 <= rank <= 1000:
        return "501-1000"
    return "unknown"


def _assessment(status, evidence, *, ident=None, symbol=None, rank=None,
                band="unknown", rank_observed_at=None, route=None,
                bar_end=None, raw=None, decision="not_evaluated"):
    return {
        "status": status,
        "evidenceStatus": evidence,
        "assetIdentity": {"id": ident, "symbol": symbol},
        "rank": rank,
        "rankObservedAt": rank_observed_at,
        "rankBand": band,
        "route": route,
        "barEndMs": bar_end,
        "decision": {"status": decision, "rawMatch": raw},
    }


def _bounded_seen(value):
    if not isinstance(value, list):
        return []
    return [entry for entry in value[-MAX_SEEN:]
            if (isinstance(entry, list) and len(entry) == 4
                and isinstance(entry[0], str) and isinstance(entry[1], str)
                and isinstance(entry[2], str) and type(entry[3]) is int
                and all(len(part) <= MAX_KEY_LENGTH for part in entry[:3]))]


def _bounded_cooldowns(value):
    if not isinstance(value, dict):
        return {}
    items = [(ident, stamp) for ident, stamp in value.items()
             if isinstance(ident, str) and len(ident) <= MAX_KEY_LENGTH and type(stamp) is int]
    return dict(sorted(items, key=lambda item: item[1])[-MAX_COOLDOWNS:])


def _route(bar):
    return {"exchange": bar.market[0], "symbol": bar.market[1]}


def _resolve_pending(previous, receipt, observed):
    fresh = {
        "protocol": PROTOCOL,
        "observedMs": observed,
        "seen": _bounded_seen(previous.get("seen")),
        "cooldowns": _bounded_cooldowns(previous.get("cooldowns")),
        "unknownCooldownUntilMs": (previous.get("unknownCooldownUntilMs", 0)
                                   if type(previous.get("unknownCooldownUntilMs", 0)) is int else 0),
        "pending": None,
    }
    if previous.get("reset"):
        fresh["unknownCooldownUntilMs"] = max(
            fresh["unknownCooldownUntilMs"], previous.get("observedMs", 0) + HOUR
            if type(previous.get("observedMs")) is int else observed + HOUR)
    if not previous and receipt:
        fresh["unknownCooldownUntilMs"] = max(fresh["unknownCooldownUntilMs"], receipt[1] + HOUR)

    pending = previous.get("pending")
    if (not isinstance(pending, dict) or not pending.get("candidate")
            or not isinstance(pending.get("id"), str)
            or len(pending.get("id", "")) > MAX_KEY_LENGTH
            or type(pending.get("barEndMs")) is not int
            or not isinstance(pending.get("assetIdentity"), dict)
            or not isinstance(pending.get("route"), dict)
            or any(not isinstance(pending["route"].get(key), str)
                   or len(pending["route"][key]) > MAX_KEY_LENGTH
                   for key in ("exchange", "symbol"))):
        return fresh, None
    sha, committed = receipt if receipt else (None, None)
    if receipt and type(previous.get("observedMs")) is int:
        if (type(committed) is int and committed >= pending.get("barEndMs", 0)
                and committed <= pending.get("barEndMs", 0) + MAX_AGE
                and committed + 1000 > previous["observedMs"]):
            cooldown = fresh["cooldowns"].get(pending.get("id"), 0)
            if (committed >= fresh["unknownCooldownUntilMs"]
                    and committed >= cooldown + HOUR):
                status, reason = "confirmed", "The introducing commit arrived inside the candle window."
                fresh["cooldowns"][pending["id"]] = committed
                fresh["cooldowns"] = _bounded_cooldowns(fresh["cooldowns"])
            else:
                status, reason = "suppressed", "The actual publication receipt fell inside cooldown."
            available = {"status": status, "evidenceStatus": reason,
                          "firstAvailable": {"commit": sha, "availableAtMs": committed,
                                             "observedAtMs": previous["observedMs"]},
                          "assetIdentity": pending["assetIdentity"], "rank": pending["rank"],
                          "rankObservedAt": pending["rankObservedAt"], "rankBand": pending["rankBand"],
                          "route": pending["route"], "barEndMs": pending["barEndMs"],
                          "decision": {"status": "candidate", "rawMatch": True}}
        else:
            available = {"status": "suppressed", "evidenceStatus":
                         "The introducing commit arrived outside the candle window.",
                         "firstAvailable": {"commit": sha, "availableAtMs": committed,
                                            "observedAtMs": previous.get("observedMs")},
                         "assetIdentity": pending["assetIdentity"], "rank": pending["rank"],
                         "rankObservedAt": pending["rankObservedAt"], "rankBand": pending["rankBand"],
                         "route": pending["route"], "barEndMs": pending["barEndMs"],
                         "decision": {"status": "candidate", "rawMatch": True}}
    else:
        latest = pending.get("barEndMs", observed) + MAX_AGE + HOUR
        fresh["unknownCooldownUntilMs"] = max(fresh["unknownCooldownUntilMs"], latest)
        available = {"status": "suppressed", "evidenceStatus":
                     "The introducing commit time is unavailable; this candidate remains unconfirmed.",
                     "firstAvailable": {"commit": None, "availableAtMs": None,
                                        "observedAtMs": previous.get("observedMs")},
                     "assetIdentity": pending["assetIdentity"], "rank": pending["rank"],
                     "rankObservedAt": pending["rankObservedAt"], "rankBand": pending["rankBand"],
                     "route": pending["route"], "barEndMs": pending["barEndMs"],
                     "decision": {"status": "candidate", "rawMatch": True}}
    return fresh, available


def _unknown_sample(report, observations):
    slot = report.get("publicationSlotMs")
    return (type(slot) is int and observations.get("pilotAttemptSlotMs") == slot
            and isinstance(observations.get("pilotAttemptId"), str)
            and bool(observations["pilotAttemptId"]))


def forward(report, previous, receipt=None, *, source_state=None):
    observed = millis(report["observedAt"])
    if previous and previous.get("protocol") != PROTOCOL and not previous.get("reset"):
        raise ValueError("unrecognized sampled-assessment state")
    previous = previous or {}
    fresh, previous_assessment = _resolve_pending(previous, receipt, observed)
    fresh["previousAssessment"] = previous_assessment
    public = {
        "protocol": PROTOCOL,
        "mode": "observe_only",
        "observedAt": report["observedAt"],
        "availabilityClock": "introducing_git_commit_committedDate",
        "previousAssessment": previous_assessment,
    }
    observations = (source_state or {}).get("observations", {})
    observations = observations if isinstance(observations, dict) else {}
    if not _unknown_sample(report, observations):
        current = _assessment("no_sample", "No lower-rank asset was sampled in this publication.")
        public["assessment"] = current
        return fresh, public

    ident = observations["pilotAttemptId"]
    current = _assessment("no_sample", "No lower-rank asset was sampled in this publication.",
                          ident=ident)
    if len(ident) > MAX_KEY_LENGTH:
        current["status"] = "ambiguous_identity"
        current["evidenceStatus"] = "The sampled identity exceeds the observer's bounded key size."
        public["assessment"] = current
        return fresh, public
    rows = [asset for asset in report.get("assets", [])
            if isinstance(asset, dict) and asset.get("id") == ident]
    if len(rows) != 1:
        current["status"] = "ambiguous_identity"
        current["evidenceStatus"] = "The sampled identity is missing or duplicated in the publication."
        public["assessment"] = current
        return fresh, public
    asset = rows[0]
    rank = asset.get("rank")
    symbol = asset.get("symbol") if isinstance(asset.get("symbol"), str) else None
    c = coverage(report)
    if (c is None or ident in c["duplicateIds"] or ident in c["staleAssets"]
            or (symbol and symbol.lower() in c["duplicateSymbols"])):
        current = _assessment(
            "ambiguous_identity", "The sampled asset identity is stale, duplicated, or unverified.",
            ident=ident, symbol=symbol, rank=rank, rank_observed_at=asset.get("rankObservedAt"))
        public["assessment"] = current
        return fresh, public
    if symbol is None or len(symbol) > MAX_KEY_LENGTH:
        current = _assessment(
            "ambiguous_identity", "The sampled symbol is missing or exceeds the observer's bounded key size.",
            ident=ident, symbol=symbol, rank=rank, rank_observed_at=asset.get("rankObservedAt"))
        public["assessment"] = current
        return fresh, public
    rank_ok = valid_rank(asset, observed, observed)
    band = rank_band(rank) if type(rank) is int else "unknown"
    duplicate_ranks = c.get("duplicateRanks", []) if c else []
    if isinstance(duplicate_ranks, dict):
        duplicate_ranks = list(duplicate_ranks)
    rank_counts = {}
    for row in report.get("assets", []):
        value = row.get("rank") if isinstance(row, dict) else None
        if type(value) is int:
            rank_counts[value] = rank_counts.get(value, 0) + 1
    rank_ambiguous = (bool(c["duplicateIds"]) or bool(duplicate_ranks)
                      or rank_counts.get(rank, 0) > 1)
    if not rank_ok or rank_ambiguous or band == "unknown":
        current = _assessment(
            "unknown_rank", "The sampled rank is missing, stale, outside the assessed bands, or ambiguous.",
            ident=ident, symbol=symbol, rank=rank, rank_observed_at=asset.get("rankObservedAt"))
        public["assessment"] = current
        return fresh, public
    if ident in EXCLUDED_IDS:
        current = _assessment("policy_excluded", "The sampled ID is excluded by the frozen research policy.",
                              ident=ident, symbol=symbol, rank=rank, band=band,
                              rank_observed_at=asset.get("rankObservedAt"))
        public["assessment"] = current
        return fresh, public

    interval = asset.get("intervals")
    market = interval.get("market") if isinstance(interval, dict) else None
    route_key = ((market.get("exchange"), market.get("symbol"))
                 if isinstance(market, dict) else None)
    if (route_key and any(not isinstance(part, str) or len(part) > MAX_KEY_LENGTH
                          for part in route_key)):
        current = _assessment("ambiguous_identity", "The verified market route is not safely bounded.",
                              ident=ident, symbol=symbol, rank=rank, band=band,
                              rank_observed_at=asset.get("rankObservedAt"))
        public["assessment"] = current
        return fresh, public
    owners = [row for row in report.get("assets", [])
              if isinstance(row, dict)
              and isinstance(row.get("intervals"), dict)
              and isinstance(row["intervals"].get("market"), dict)
              and (row["intervals"]["market"].get("exchange"),
                   row["intervals"]["market"].get("symbol")) == route_key]
    if route_key and len({row.get("id") for row in owners}) != 1:
        current = _assessment("ambiguous_identity", "The verified market route has multiple asset owners.",
                              ident=ident, symbol=symbol, rank=rank, band=band,
                              rank_observed_at=asset.get("rankObservedAt"))
        public["assessment"] = current
        return fresh, public

    bar = extract(asset, observed, observed)
    if bar is None:
        current = _assessment(
            "gaps", "The latest closed candle or its verified route is unavailable.",
            ident=ident, symbol=symbol, rank=rank, band=band,
            rank_observed_at=asset.get("rankObservedAt"))
        public["assessment"] = current
        return fresh, public
    state = source_state if isinstance(source_state, dict) else {}
    slot = report.get("publicationSlotMs")
    if (state.get("updatedAt") != report["observedAt"]
            or state.get("publicationSlotMs") != slot
            or observations.get("pilotAttemptSlotMs") != slot):
        current = _assessment(
            "gaps", "The sampled candle and scanner state are not from the same publication.",
            ident=ident, symbol=symbol, rank=rank, band=band,
            rank_observed_at=asset.get("rankObservedAt"), route=_route(bar), bar_end=bar.end)
        public["assessment"] = current
        return fresh, public
    series = observations.get("series", {}).get(ident)
    bars = state_bars(series, bar, observed) if isinstance(series, dict) else None
    if bars is None:
        if (isinstance(series, dict) and route_key
                and (series.get("exchange"), series.get("symbol")) != route_key):
            current = _assessment(
                "ambiguous_identity", "The saved candle history belongs to a different market route.",
                ident=ident, symbol=symbol, rank=rank, band=band,
                rank_observed_at=asset.get("rankObservedAt"), route=_route(bar), bar_end=bar.end)
        else:
            current = _assessment(
                "gaps", "The saved series does not verify the latest candle on its route.",
                ident=ident, symbol=symbol, rank=rank, band=band,
                rank_observed_at=asset.get("rankObservedAt"), route=_route(bar), bar_end=bar.end)
        public["assessment"] = current
        return fresh, public
    baseline = bars[-13:]
    if (len(baseline) != 13
            or any(item.end != baseline[-1].end - STEP * (12 - index)
                   for index, item in enumerate(baseline))):
        current = _assessment("gaps", "Thirteen consecutive verified five-minute candles are not available.",
                              ident=ident, symbol=symbol, rank=rank, band=band,
                              rank_observed_at=asset.get("rankObservedAt"),
                              route=_route(bar), bar_end=bar.end)
        public["assessment"] = current
        return fresh, public
    key = [ident, bar.market[0], bar.market[1], bar.end]
    seen = fresh["seen"]
    same_id_route = [entry[3] for entry in seen
                     if entry[:3] == key[:3] and type(entry[3]) is int]
    if key in seen or (same_id_route and bar.end < max(same_id_route)):
        current = _assessment("duplicate", "This route candle was already assessed or is out of order.",
                              ident=ident, symbol=symbol, rank=rank, band=band,
                              rank_observed_at=asset.get("rankObservedAt"),
                              route=_route(bar), bar_end=bar.end, decision="duplicate")
        public["assessment"] = current
        return fresh, public
    seen.append(key)
    fresh["seen"] = seen[-MAX_SEEN:]
    if any(item.volume <= 0 for item in baseline):
        current = _assessment(
            "insufficient_evidence", "At least one required candle has non-positive quote volume.",
            ident=ident, symbol=symbol, rank=rank, band=band,
            rank_observed_at=asset.get("rankObservedAt"),
            route=_route(bar), bar_end=bar.end, decision="insufficient_evidence")
        public["assessment"] = current
        return fresh, public
    raw = classify(baseline)
    cooldown = fresh["cooldowns"].get(ident, 0)
    earliest = max(bar.end, fresh["unknownCooldownUntilMs"], cooldown + HOUR)
    candidate = raw is True and earliest <= bar.end + MAX_AGE
    if raw is None:
        status, evidence, decision = ("insufficient_evidence",
                                      "The 13-bar rule could not be evaluated.",
                                      "insufficient_evidence")
    elif raw is False:
        status, evidence, decision = "no_match", "The 13-bar rule did not match.", "no_match"
    elif candidate:
        status, evidence, decision = (
            "provisional", "A first available candidate awaits its actual publication receipt.",
            "candidate")
        fresh["pending"] = {
            "candidate": True,
            "id": ident,
            "assetIdentity": {"id": ident, "symbol": symbol},
            "rank": rank,
            "rankObservedAt": asset.get("rankObservedAt"),
            "rankBand": band,
            "route": _route(bar),
            "barEndMs": bar.end,
            "close": bar.close,
        }
    else:
        status, evidence, decision = (
            "cooldown", "The candidate is suppressed by the persisted cooldown.", "cooldown")
    current = _assessment(status, evidence, ident=ident, symbol=symbol, rank=rank,
                          band=band, rank_observed_at=asset.get("rankObservedAt"),
                          route=_route(bar), bar_end=bar.end, raw=raw, decision=decision)
    if raw is True:
        current["earliestPublicationMs"] = earliest
        current["latestPublicationMs"] = bar.end + MAX_AGE
    public["assessment"] = current
    return fresh, public


def unavailable(report, reason="observer_error"):
    observed = report.get("observedAt")
    return ({"protocol": PROTOCOL, "observedMs": millis(observed), "seen": [],
             "cooldowns": {}, "unknownCooldownUntilMs": 0, "pending": None, "reset": True},
            {"protocol": PROTOCOL, "mode": "observe_only", "observedAt": observed,
             "availabilityClock": "introducing_git_commit_committedDate",
             "previousAssessment": None,
             "assessment": _assessment("unavailable", "Optional assessment unavailable.",
                                       decision=reason)})
