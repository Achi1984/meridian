"""Offline outcomes for published first-sample assessments; never fetches market data."""
import argparse
from collections import Counter, defaultdict
import gzip
import io
import json
import math
import os
import re
import subprocess

from altcoin_sampled_history import (
    CLASSIFIER_COMMIT, EXCLUDED_IDS, STEP, classify, coverage, extract, millis, state_bars, valid_rank,
)

ARTIFACT = "spot-discovery-first-sample.json"
REPORT = "spot-discovery.json"
STATE = "spot-discovery-state.json.gz"
STATE_KEY = "altcoinSampledFirstSample"
HOUR = 12 * STEP
MAX_STATE_BYTES = 64_000_000


def _git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", repo, *args],
        env={**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1",
             "GIT_NO_REPLACE_OBJECTS": "1"})


def _json_at(repo, commit, path):
    return json.loads(_git(repo, "show", f"{commit}:{path}"))


def _unpack_state(raw):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        data = stream.read(MAX_STATE_BYTES + 1)
    if len(data) > MAX_STATE_BYTES:
        raise ValueError("decompressed state exceeds limit")
    envelope = json.loads(data)
    if envelope.get("format") != 1 or not isinstance(envelope.get("state"), dict):
        raise ValueError("invalid discovery state envelope")
    return envelope["state"]


def _compact_input(artifact, report, state, tracked):
    """Retain evidence for screened IDs after checking full-publication ownership."""
    screen = artifact.get("assessment") or {}
    ident = (screen.get("assetIdentity") or {}).get("id")
    if isinstance(ident, str) and screen.get("status") in ("no_match", "provisional"):
        tracked.add(ident)
    assets = report.get("assets", [])
    routes, ranks = defaultdict(set), Counter()
    retained = []
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        market = (asset.get("intervals") or {}).get("market") or {}
        route = _route_tuple(market)
        if route:
            routes[route].add(asset.get("id"))
        if type(asset.get("rank")) is int:
            ranks[asset["rank"]] += 1
        if asset.get("id") in tracked:
            slim = {k: asset[k] for k in ("id", "symbol", "rank", "fresh", "observedAt", "rankObservedAt")
                    if k in asset}
            intervals = asset.get("intervals") or {}
            slim["intervals"] = {k: intervals[k] for k in ("observedAt", "market", "status", "fiveMinute")
                                 if k in intervals}
            if isinstance(slim["intervals"].get("fiveMinute"), dict):
                slim["intervals"]["fiveMinute"] = {k: v for k, v in intervals["fiveMinute"].items()
                                                    if k != "bars"}
            retained.append(slim)
    c = coverage(report)
    grouped = {k: c[k] for k in ("duplicateIds", "staleAssets", "duplicateSymbols")} if c else {}
    if c:
        grouped["duplicateRanks"] = list(c.get("duplicateRanks", ())) or [r for r, n in ranks.items() if n > 1]
    result = {"observedAt": report.get("observedAt"), "publicationSlotMs": report.get("publicationSlotMs"),
              "coverage": grouped, "assets": retained,
              "_ambiguousRoutes": {route for route, owners in routes.items() if len(owners) != 1}}
    obs = state.get("observations") or {}
    selected = obs.get("pilotAttemptId")
    series_ids = {row["id"] for row in retained if row["intervals"].get("fiveMinute") and
                  (row["id"] == selected or type(row.get("rank")) is int and row["rank"] <= 100)}
    series = obs.get("series") or {}
    compact_state = {"updatedAt": state.get("updatedAt"),
                     "publicationSlotMs": state.get("publicationSlotMs"),
                     "observations": {"pilotAttemptId": selected,
                                      "pilotAttemptSlotMs": obs.get("pilotAttemptSlotMs"),
                                      "series": {i: series[i] for i in series_ids if i in series}}}
    return result, compact_state


def archive(repo, revision, limit=153):
    """Read immutable, locally available publication commits without network access."""
    if not re.fullmatch(r"[a-fA-F0-9]{40}", revision) or type(limit) is not int or limit < 1:
        raise ValueError("full immutable SHA and positive limit required")
    commits = _git(repo, "log", "--first-parent", "-n", str(limit),
                   "--format=%H %ct", revision, "--", REPORT).decode().splitlines()
    if not commits:
        raise ValueError("no first-sample publications")
    # A shallow boundary has a real parent but Git diff-tree --root describes
    # every inherited file as newly added. Never use it to authenticate origins.
    tracked = set()
    for line in reversed(commits):
        commit, seconds = line.split()
        # A scanner publication can omit either optional file under payload
        # pressure. It still provides direct outcomes after pilot activation.
        if not _git(repo, "ls-tree", commit, "--", ARTIFACT):
            continue
        changed = set(_git(repo, "diff-tree", "--root", "--no-commit-id", "--name-only",
                           "-r", commit).decode().splitlines())
        if (len(_git(repo, "rev-list", "--parents", "-1", commit).split()) == 1
                and any(line.startswith(b"parent ") for line in
                        _git(repo, "cat-file", "-p", commit).split(b"\n\n", 1)[0].splitlines())):
            continue
        report = _json_at(repo, commit, REPORT)
        state, artifact = {}, {}
        if STATE in changed:
            loaded = _unpack_state(_git(repo, "show", f"{commit}:{STATE}"))
            slot = report.get("publicationSlotMs")
            if (loaded.get("updatedAt") == report.get("observedAt") and type(slot) is int
                    and slot == loaded.get("publicationSlotMs") and slot % STEP == 0):
                state = loaded
        if ARTIFACT in changed:
            loaded = _json_at(repo, commit, ARTIFACT)
            sampled_state = state.get(STATE_KEY) or {}
            if (loaded.get("mode") == "observe_only"
                    and loaded.get("protocol") == "sampled-first-sample-v1"
                    and loaded.get("observedAt") == report.get("observedAt")
                    and sampled_state.get("observedMs") == millis(loaded["observedAt"])
                    and sampled_state.get("artifactBlob") ==
                        _git(repo, "rev-parse", f"{commit}:{ARTIFACT}").decode().strip()):
                artifact = loaded
        compact_report, compact_state = _compact_input(artifact, report, state, tracked)
        yield commit, int(seconds) * 1000, artifact, compact_report, compact_state


def _route_tuple(route):
    if not isinstance(route, dict):
        return None
    exchange, symbol = route.get("exchange"), route.get("symbol")
    return (exchange, symbol) if all(isinstance(x, str) and x for x in (exchange, symbol)) else None


def _assets_by_id(report):
    result = defaultdict(list)
    for asset in report.get("assets", []):
        if isinstance(asset, dict) and isinstance(asset.get("id"), str):
            result[asset["id"]].append(asset)
    return result


def _direct_bar(report, publication_ms, ident, route):
    c = coverage(report)
    if (c is None or ident in c["duplicateIds"] or ident in c["staleAssets"]
            or route in report.get("_ambiguousRoutes", ())):
        return None
    rows = _assets_by_id(report).get(ident, [])
    if len(rows) != 1:
        return None
    asset = rows[0]
    symbol = asset.get("symbol")
    if isinstance(symbol, str) and symbol.lower() in c["duplicateSymbols"]:
        return None
    try:
        observed = millis(report["observedAt"])
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    bar = extract(asset, observed, publication_ms)
    if bar is None or bar.market[:2] != route:
        return None
    owners = set()
    for other in report.get("assets", []):
        try:
            market = other["intervals"]["market"]
            if (market["exchange"], market["symbol"]) == route:
                owners.add(other["id"])
        except (KeyError, TypeError):
            continue
    return bar if owners == {ident} else None


def _origin_bar(origin):
    commit, published, artifact, report, source_state = origin
    assessment = artifact.get("assessment")
    try:
        ident = assessment["assetIdentity"]["id"]
        route = _route_tuple(assessment["route"])
        bar_end = assessment["barEndMs"]
        observed = millis(report["observedAt"])
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    if not isinstance(ident, str) or route is None or type(bar_end) is not int:
        return None
    c = coverage(report)
    if c is None or c["duplicateIds"] or c.get("duplicateRanks") or ident in EXCLUDED_IDS:
        return None
    rows = _assets_by_id(report).get(ident, [])
    if (len(rows) != 1 or rows[0].get("rank") != assessment.get("rank")
            or rows[0].get("rankObservedAt") != assessment.get("rankObservedAt")
            or rows[0].get("symbol") != assessment["assetIdentity"].get("symbol")):
        return None
    if not valid_rank(rows[0], observed, published):
        return None
    ranks = [row.get("rank") for row in report.get("assets", []) if isinstance(row, dict)]
    if any(n > 1 for n in Counter(rank for rank in ranks if type(rank) is int).values()):
        return None
    bar = _direct_bar(report, published, ident, route)
    if bar is None or bar.end != bar_end:
        return None
    observations = source_state.get("observations", {})
    slot = report.get("publicationSlotMs")
    if (artifact.get("mode") != "observe_only" or artifact.get("protocol") != "sampled-first-sample-v1"
            or type(slot) is not int or slot % STEP or not slot <= observed <= published
            or source_state.get("updatedAt") != report["observedAt"]
            or source_state.get("publicationSlotMs") != slot
            or not isinstance(observations, dict) or observations.get("pilotAttemptSlotMs") != slot
            or observations.get("pilotAttemptId") != ident):
        return None
    series = observations.get("series", {}).get(ident)
    bars = state_bars(series, bar, observed)
    raw = (assessment.get("decision") or {}).get("rawMatch")
    if type(raw) is not bool or bars is None or classify(bars[-13:]) is not raw:
        return None
    return ident, route, bar


def _cached_bars(source_state, report, ident, current, ends):
    """Only a matching, freshly verified series authenticates older cached closes."""
    observations = source_state.get("observations") if isinstance(source_state, dict) else None
    if current is None or not isinstance(observations, dict):
        return {}
    assets = _assets_by_id(report).get(ident, [])
    if len(assets) != 1:
        return {}
    # Rank can change after the decision. Above 100 a real sample is mandatory.
    rank = assets[0].get("rank")
    if type(rank) is not int or rank < 1:
        return {}
    if rank > 100 and (observations.get("pilotAttemptId") != ident
                       or type(report.get("publicationSlotMs")) is not int
                       or observations.get("pilotAttemptSlotMs") != report["publicationSlotMs"]):
        return {}
    series = observations.get("series")
    if not isinstance(series, dict):
        return {}
    bars = state_bars(series.get(ident), current, millis(report["observedAt"]))
    if bars is None:
        return {}
    return {bar.end: (bar.open, bar.close, bar.volume) for bar in bars if bar.end in ends}


def _outcome(record, publications, cutoff_ms):
    origin = record["publicationAtMs"]
    horizon = origin + HOUR
    ends = range((origin // STEP + 1) * STEP, horizon + 1, STEP)
    expected = set(ends)
    baseline_end = record["referenceCandleEndMs"]
    check_ends = expected | {baseline_end}
    def baseline_mismatch(value):
        return (value[1] != record["referenceClose"]
                or ("referenceOpen" in record and value[0] != record["referenceOpen"])
                or ("referenceVolume" in record and value[2] != record["referenceVolume"]))
    ident = record["id"]
    route = (record["route"]["exchange"], record["route"]["symbol"])
    direct, direct_commits = {}, {}
    cached, conflicts, delayed_conflicts = {}, set(), set()
    complete_direct = first_conflict = complete_cache = None
    for commit, published, _, report, source_state in publications:
        if not origin < published <= cutoff_ms:
            continue
        bar = _direct_bar(report, published, ident, route)
        if bar is None:
            continue
        value = (bar.open, bar.close, bar.volume)
        if bar.end == baseline_end and baseline_mismatch(value):
            conflicts.add(bar.end)
            if first_conflict is None:
                first_conflict = commit, published
        if bar.end in expected:
            if bar.end in direct and direct[bar.end] != value:
                conflicts.add(bar.end)
                if first_conflict is None:
                    first_conflict = (commit, published)
            else:
                direct[bar.end] = value
                direct_commits.setdefault(bar.end, commit)
            if bar.end in cached and cached[bar.end] != value:
                delayed_conflicts.add(bar.end)
            if len(direct) == len(ends) and complete_direct is None:
                complete_direct = commit, published

        history = _cached_bars(source_state, report, ident, bar, check_ends)
        for end, value in history.items():
            if end == baseline_end:
                if baseline_mismatch(value):
                    delayed_conflicts.add(end)
                continue
            if (cached.setdefault(end, value) != value or end in conflicts
                    or (end in direct and direct[end] != value)):
                delayed_conflicts.add(end)
        if (complete_cache is None and len(cached) == len(ends) and not delayed_conflicts
                and all(value[2] > 0 for value in cached.values())):
            complete_cache = {"commit": commit, "availableAtMs": published, "windowCloses": len(ends),
                              "coverageSource": "single_cache" if expected <= history.keys() else "cumulative_caches"}

    mature = cutoff_ms >= horizon
    def first_hit(values):
        return next((end for end in ends if values[end][1] / record["referenceClose"] >= 1.10), None)

    hit_end = None
    available = evidence_commit = None
    if conflicts:
        status = "conflicted"
        evidence_commit, available = first_conflict
    elif not mature:
        status = "immature"
    elif complete_direct is None:
        status = "incomplete"
    else:
        hit_end = first_hit(direct)
        status = "hit" if hit_end is not None else "miss"
        evidence_commit, last_required_publication = complete_direct
        available = max(horizon, last_required_publication)

    if delayed_conflicts:
        delayed_status = "conflicted"
    elif not mature:
        delayed_status = "immature"
    elif complete_cache is None:
        delayed_status = "incomplete"
    else:
        delayed_status = "hit" if first_hit(cached) is not None else "miss"
    record.update({
        "outcomeStatus": status,
        "outcomeWindow": {"startsAfterMs": origin, "firstCloseMs": ends[0],
                          "lastCloseMs": ends[-1], "expectedStrictFiveMinuteCloses": len(ends)},
        "directCoverage": {
            "observedCloses": len(set(direct) - conflicts),
            "missingCloses": [end for end in ends if end not in direct],
            "conflictingCloses": sorted(conflicts),
        },
        "outcomeWindowEndsAtMs": horizon, "outcomeEvaluationCutoffAtMs": cutoff_ms,
        "outcomeAvailableAtMs": available, "outcomeEvidenceCommit": evidence_commit,
        "hitAtMs": hit_end, "hitEvidenceCommit": direct_commits.get(hit_end),
        "delayedResearchEvidence": {
            "status": delayed_status, "label": "delayed_cached_research_only",
            "firstCompleteEvidence": complete_cache,
            "conflictingCloses": sorted(delayed_conflicts),
            "outcomeAvailableAtMs": (max(horizon, complete_cache["availableAtMs"])
                                     if delayed_status in ("hit", "miss") else None),
        },
    })


def study(publications):
    publications = list(publications)
    if not publications:
        raise ValueError("no first-sample publications")
    if any(a[1] > b[1] for a, b in zip(publications, publications[1:])):
        raise ValueError("non-monotonic publication timeline")
    origins = {item[0]: item for item in publications}
    cutoff_ms = publications[-1][1]
    records, seen = [], set()
    screens = {sha: artifact["assessment"] for sha, _, artifact, _, _ in publications
               if isinstance(artifact.get("assessment"), dict) and artifact["assessment"].get("status")}
    receipt_status = {}
    ordered = {item[0]: index for index, item in enumerate(publications)}
    for commit, committed_ms, artifact, report, _ in publications:
        previous = artifact.get("previousAssessment")
        if not isinstance(previous, dict):
            continue
        available = previous.get("firstAvailable")
        if not isinstance(available, dict):
            continue
        origin_sha = available.get("commit")
        origin = origins.get(origin_sha)
        if origin is None or origin_sha in seen or ordered[origin_sha] >= ordered[commit]:
            continue
        receipt_status.setdefault(origin_sha, "unverified_receipt")
        if previous.get("status") not in ("no_match", "confirmed"):
            receipt_status[origin_sha] = "not_scored_" + str(previous.get("status"))
            continue
        if (artifact.get("mode") != "observe_only" or artifact.get("protocol") != "sampled-first-sample-v1"
                or artifact.get("observedAt") != report.get("observedAt")):
            continue
        source_commit, source_published, source_artifact, source_report, _ = origin
        assessment = source_artifact.get("assessment")
        if not isinstance(assessment, dict):
            continue
        raw = (assessment.get("decision") or {}).get("rawMatch")
        status = previous["status"]
        kind = "confirmed_warning" if status == "confirmed" and raw is True else (
            "no_match_control" if status == "no_match" and raw is False else None)
        if kind is None or assessment.get("status") != ("provisional" if raw else "no_match"):
            continue
        try:
            screened_ms = millis(source_artifact["observedAt"])
            identity = assessment["assetIdentity"]
            rank = assessment["rank"]
            band = assessment["rankBand"]
            route = assessment["route"]
            route_key = _route_tuple(route)
            bar_end = assessment["barEndMs"]
            checked_at = previous.get("receiptCheckedAtMs")
            previous_decision = previous.get("decision", {})
            if (assessment["decision"].get("status") != ("candidate" if raw else "no_match")
                    or previous.get("rankObservedAt") != assessment.get("rankObservedAt")
                    or available.get("availableAtMs") != source_published
                    or available.get("observedAtMs") != screened_ms
                    or type(checked_at) is not int
                    or not source_published <= checked_at <= millis(artifact["observedAt"])
                    or committed_ms < checked_at
                    or source_artifact.get("observedAt") != source_report.get("observedAt")
                    or identity.get("id") != previous["assetIdentity"].get("id")
                    or identity.get("symbol") != previous["assetIdentity"].get("symbol")
                    or route_key != _route_tuple(previous.get("route"))
                    or previous.get("rank") != rank
                    or previous.get("rankBand") != band
                    or previous.get("barEndMs") != bar_end
                    or previous_decision.get("rawMatch") is not raw
                    or previous_decision.get("status") != ("candidate" if raw else "no_match")
                    or type(rank) is not int
                    or band != ("101-500" if 101 <= rank <= 500 else
                                "501-1000" if 501 <= rank <= 1000 else "unknown")
                    or band == "unknown"):
                continue
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            continue
        verified = _origin_bar(origin)
        if verified is None:
            continue
        ident, verified_route, baseline = verified
        if ident != identity.get("id") or verified_route != route_key or baseline.end != bar_end:
            continue
        seen.add(origin_sha)
        receipt_status[origin_sha] = kind
        records.append({
            "kind": kind, "id": ident, "rank": rank, "rankBand": band,
            "route": {"exchange": verified_route[0], "symbol": verified_route[1]},
            "screeningAtMs": screened_ms,
            "confirmationAtMs": previous["receiptCheckedAtMs"],
            "confirmationPublicationAtMs": committed_ms,
            "confirmationCommit": commit,
            "publicationAtMs": source_published,
            "publicationCommit": source_commit,
            "referenceCandleEndMs": baseline.end, "referenceClose": baseline.close,
            "referenceOpen": baseline.open, "referenceVolume": baseline.volume,
        })
    groups = {}
    for record in sorted(records, key=lambda row: row["publicationAtMs"]):
        key = (record["id"], record["route"]["exchange"], record["route"]["symbol"])
        prior_commit, prior_end = groups.get(key, (None, 0))
        start = record["publicationAtMs"]
        # Windows use (start, end]; two touching windows do not share closes.
        record["overlapGroup"] = prior_commit if prior_end > start else record["publicationCommit"]
        groups[key] = (record["overlapGroup"], start + HOUR)
        _outcome(record, publications, cutoff_ms)
        record["cohortOutcomeAvailableAtMs"] = (
            max(record["outcomeAvailableAtMs"], record["confirmationPublicationAtMs"])
            if record["outcomeAvailableAtMs"] is not None else None)
    counters = {}
    for band in ("101-500", "501-1000"):
        rows = [item for item in records if item["rankBand"] == band]
        status_counts = Counter(item["outcomeStatus"] for item in rows)
        counts = {
            "assessments": len(rows),
            "controls": sum(item["kind"] == "no_match_control" for item in rows),
            "confirmedWarnings": sum(item["kind"] == "confirmed_warning" for item in rows),
            "hitsAtLeast10Pct": status_counts["hit"],
            "misses": status_counts["miss"],
            "immature": status_counts["immature"],
            "incomplete": status_counts["incomplete"],
            "conflicted": status_counts["conflicted"],
        }
        band_screens = {sha: item for sha, item in screens.items() if item.get("rankBand") == band}
        counts["delayedCachedComplete"] = sum(
            r["delayedResearchEvidence"]["firstCompleteEvidence"] is not None for r in rows)
        counts["delayedResearchStatusCounts"] = dict(Counter(
            r["delayedResearchEvidence"]["status"] for r in rows))
        counts["screenedAssessments"] = len(band_screens)
        counts["screeningStatusCounts"] = dict(Counter(item["status"] for item in band_screens.values()))
        counts["unscoredScreenings"] = len(band_screens) - len(rows)
        counts["strictOutcomesByCohort"] = {
            kind: dict(Counter(r["outcomeStatus"] for r in rows if r["kind"] == kind))
            for kind in ("no_match_control", "confirmed_warning")}
        counts["delayedResearchByCohort"] = {
            kind: dict(Counter(r["delayedResearchEvidence"]["status"] for r in rows if r["kind"] == kind))
            for kind in ("no_match_control", "confirmed_warning")}
        counts["resolvedDenominator"] = counts["hitsAtLeast10Pct"] + counts["misses"]
        counts["hitRate"] = (counts["hitsAtLeast10Pct"] / counts["resolvedDenominator"]
                             if counts["resolvedDenominator"] else None)
        counters[band] = counts
    return {
        "protocol": "first-sample-outcomes-v1",
        "classifierCommit": CLASSIFIER_COMMIT,
        "publications": len(publications),
        "firstPublicationCommit": publications[0][0],
        "lastPublicationCommit": publications[-1][0],
        "outcomeCutoffMs": cutoff_ms,
        "rankBands": counters,
        "coverage": {
            "pairedPostActivationPublications": sum(bool(item[2]) for item in publications),
            "withoutPairedArtifact": sum(not item[2] for item in publications),
            "screenedAssessments": len(screens),
            "scoredAssessments": len(records),
            "windowGroups": len({r["overlapGroup"] for r in records}),
            "unknownBandScreenings": sum(a.get("rankBand") not in counters for a in screens.values()),
            "unresolved": sum(item["outcomeStatus"] in
                              ("immature", "incomplete", "conflicted") for item in records),
            "overlappingWindowsAreIndependentEvents": False,
            "outcomeRule": "Require 12 verified subsequent 5-minute closes and 60-minute maturity. "
                           "A hit reaches at least 110% of the original reference close.",
        },
        "assessments": records,
        "unscoredScreenings": [
            {"publicationCommit": sha, "id": (a.get("assetIdentity") or {}).get("id"),
             "rankBand": a.get("rankBand"), "screeningStatus": a["status"],
             "reason": receipt_status.get(sha, "awaiting_receipt" if a["status"] in
                                          ("no_match", "provisional") else a["status"])}
            for sha, a in screens.items() if sha not in seen],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--revision", required=True, help="full immutable local Git commit SHA")
    parser.add_argument("--limit", type=int, default=153)
    args = parser.parse_args()
    publications = list(archive(args.repo, args.revision, args.limit))
    result = study(publications)
    result.update(archiveRevision=args.revision, publicationLimit=args.limit,
                  limitReached=len(publications) == args.limit,
                  shallowRepository=_git(args.repo, "rev-parse", "--is-shallow-repository")
                  .decode().strip() == "true")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
