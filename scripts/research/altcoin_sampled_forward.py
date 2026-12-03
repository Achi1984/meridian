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

    # Only the actual commit that introduced the paired state and sidecar can
    # settle a first observation. Git commit timestamps have second precision.
    pending = previous.get("pending")
    if not isinstance(pending, dict):
        return fresh, None
    sha, committed = receipt or (None, None)
    ident = pending["id"]
    origin = previous["observedMs"]
    latest = pending["latestPublicationMs"]
    raw = pending["rawMatch"]
    if not receipt:
        status, reason = "suppressed", "The introducing commit time is unavailable."
        if raw is True:
            fresh["cooldowns"][ident] = max(fresh["cooldowns"].get(ident, 0), latest)
    elif not origin <= committed <= min(latest, observed):
        fresh["seen"] = [row for row in fresh["seen"]
                         if (row[0], row[3]) != (ident, pending["barEndMs"])]
        status, reason = "suppressed", "The introducing commit did not meet the frozen evidence timestamps."
    elif raw is not True:
        status, reason = "no_match", "The originating commit verifies the evaluated non-match."
    elif committed < pending.get("priorTopUntilMs", 0):
        status, reason = "unknown_prior_cooldown", "Prior top-100 cooldown evidence is unavailable."
    elif committed < max(fresh["unknownCooldownUntilMs"], fresh["cooldowns"].get(ident, 0) + HOUR):
        status, reason = "cooldown", "The introducing commit fell inside this asset's cooldown."
    else:
        status, reason = "confirmed", "The introducing commit verifies the original candidate."
        fresh["cooldowns"][ident] = committed
    fresh["cooldowns"] = _bounded_cooldowns(fresh["cooldowns"])
    available = {key: pending[key] for key in ("assetIdentity", "rank", "rankObservedAt", "rankBand", "route", "barEndMs")}
    available.update(status=status, evidenceStatus=reason,
                     firstAvailable={"commit": sha, "availableAtMs": committed, "observedAtMs": origin},
                     receiptCheckedAtMs=observed,
                     decision={"status": "candidate" if raw else "no_match", "rawMatch": raw})
    return fresh, available


def _recent_evidence(previous, observed, receipt):
    # A 13-bar decision can reach at most 14 five-minute steps into the past.
    # Retain exactly that horizon for the one rotating sample per slot.
    cutoff = observed - HOUR - MAX_AGE
    recent = {}
    for ident, exchange, pair, end, values in previous.get("barEvidence", ()):
        if end >= cutoff:
            recent[(ident, exchange, pair, end)] = values
    staged = previous.get("currentEvidence")
    if staged and receipt and previous["observedMs"] <= receipt[1] <= staged["latestMs"]:
        for end, *values in staged["bars"]:
            key = (*staged["market"], end)
            if end >= cutoff and recent.setdefault(key, values) != values:
                recent[key] = None  # Contradictions persist for the decision horizon.
    return recent


def _top_visits(report, previous, observed, receipt):
    visits = {ident: until for ident, until in previous.get("topUntil", {}).items()
              if until > observed}
    if receipt and previous.get("observedMs", observed) <= receipt[1]:
        for ident in previous.get("currentTop", ()):
            if receipt[1] + HOUR > observed:
                visits[ident] = receipt[1] + HOUR
    current = [asset["id"] for asset in report.get("assets", ()) if
               isinstance(asset, dict) and isinstance(asset.get("id"), str)
               and len(asset["id"]) <= MAX_KEY_LENGTH and asset.get("fresh") is True
               and valid_rank(asset, observed, observed) and asset["rank"] <= 100]
    return visits, current[:100]


def _has_attempt(report, observations):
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
    recent = _recent_evidence(previous, observed, receipt)
    fresh["barEvidence"] = [[*key, value] for key, value in recent.items()]
    fresh["topUntil"], fresh["currentTop"] = _top_visits(report, previous, observed, receipt)
    public = {
        "protocol": PROTOCOL,
        "mode": "observe_only",
        "observedAt": report["observedAt"],
        "availabilityClock": "introducing_git_commit_committedDate",
        "previousAssessment": previous_assessment,
    }
    observations = (source_state or {}).get("observations", {})
    observations = observations if isinstance(observations, dict) else {}
    if not _has_attempt(report, observations):
        current = _assessment("no_sample", "No same-slot lower-rank attempt was recorded in the scanner state.")
        pilot = observations.get("diagnostics", {}).get("pilot101To1000", {})
        if (isinstance(source_state, dict) and source_state.get("updatedAt") == report["observedAt"]
                and source_state.get("publicationSlotMs") == report.get("publicationSlotMs")
                and type(pilot.get("attempted")) is int and pilot["attempted"] == 0):
            current["evidenceStatus"] = "The scanner recorded zero lower-rank attempts in this publication."
        public["assessment"] = current
        return fresh, public

    ident = observations["pilotAttemptId"]
    current = _assessment("no_sample", "No same-slot lower-rank attempt was recorded in the scanner state.",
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
                      or any(count > 1 for count in rank_counts.values()))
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
            or type(slot) is not int or slot % STEP or slot > observed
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
    latest = min(bar.end + MAX_AGE, millis(asset["rankObservedAt"]) + HOUR,
                 millis(market["observedAt"]) + 72 * HOUR - 1,
                 millis(interval["observedAt"]) + MAX_AGE)
    baseline = bars[-13:]
    fresh["currentEvidence"] = {
        "market": [ident, *bar.market[:2]], "latestMs": latest,
        "bars": [[b.end, b.open, b.close, b.volume] for b in baseline],
    }
    key = [ident, bar.market[0], bar.market[1], bar.end]
    seen = fresh["seen"]
    prior_ends = [entry[3] for entry in seen if entry[0] == ident]
    if prior_ends and bar.end <= max(prior_ends):
        current = _assessment("duplicate", "This asset candle was already assessed or is out of order.",
                              ident=ident, symbol=symbol, rank=rank, band=band,
                              rank_observed_at=asset.get("rankObservedAt"),
                              route=_route(bar), bar_end=bar.end, decision="duplicate")
        public["assessment"] = current
        return fresh, public
    seen.append(key)
    fresh["seen"] = seen[-MAX_SEEN:]
    if (len(baseline) != 13
            or any(item.end != baseline[-1].end - STEP * (12 - index)
                   for index, item in enumerate(baseline))):
        current = _assessment("gaps", "Thirteen consecutive verified five-minute candles are not available.",
                              ident=ident, symbol=symbol, rank=rank, band=band,
                              rank_observed_at=asset.get("rankObservedAt"),
                              route=_route(bar), bar_end=bar.end)
        public["assessment"] = current
        return fresh, public
    if any(recent.get((ident, *bar.market[:2], b.end), [b.open, b.close, b.volume])
           != [b.open, b.close, b.volume] for b in baseline):
        public["assessment"] = _assessment(
            "conflicting_history", "Previously verified values disagree for the same route candle.",
            ident=ident, symbol=symbol, rank=rank, band=band,
            rank_observed_at=asset.get("rankObservedAt"), route=_route(bar), bar_end=bar.end,
            decision="insufficient_evidence")
        return fresh, public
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
    top_until = fresh["topUntil"].get(ident, 0)
    earliest = max(bar.end, top_until, fresh["unknownCooldownUntilMs"], cooldown + HOUR)
    candidate = raw is True and earliest <= latest
    if raw is None:
        status, evidence, decision = ("insufficient_evidence",
                                      "The 13-bar rule could not be evaluated.",
                                      "insufficient_evidence")
    elif raw is False:
        status, evidence, decision = "no_match", "The 13-bar rule did not match.", "no_match"
    elif top_until > latest:
        status, evidence, decision = ("unknown_prior_cooldown",
            "A recent top-100 publication falls outside this observer's cooldown history.",
            "insufficient_evidence")
    elif candidate:
        status, evidence, decision = (
            "provisional", "A first available candidate awaits its actual publication receipt.",
            "candidate")
    else:
        status, evidence, decision = (
            "cooldown", "The candidate is suppressed by the persisted cooldown.", "cooldown")
    current = _assessment(status, evidence, ident=ident, symbol=symbol, rank=rank,
                          band=band, rank_observed_at=asset.get("rankObservedAt"),
                          route=_route(bar), bar_end=bar.end, raw=raw, decision=decision)
    if raw is not None:
        fresh["pending"] = {
            "id": ident, "assetIdentity": current["assetIdentity"], "rank": rank,
            "rankObservedAt": asset["rankObservedAt"], "rankBand": band, "route": current["route"],
            "barEndMs": bar.end, "latestPublicationMs": latest, "rawMatch": raw,
            "priorTopUntilMs": top_until,
        }
    if raw is True:
        current["earliestPublicationMs"] = earliest
        current["latestPublicationMs"] = latest
    public["assessment"] = current
    return fresh, public
