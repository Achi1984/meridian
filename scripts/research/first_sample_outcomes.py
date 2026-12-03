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
    STEP, classify, coverage, extract, millis, state_bars, valid_rank,
)

ARTIFACT = "spot-discovery-first-sample.json"
REPORT = "spot-discovery.json"
STATE = "spot-discovery-state.json.gz"
STATE_KEY = "altcoinSampledFirstSample"
OPTIONAL_PUBLICATION_FILES = {"spot-discovery-bars.json", "spot-discovery-early-warning.json"}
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


def archive(repo, revision, limit=153):
    """Read immutable, locally available publication commits without network access."""
    if not re.fullmatch(r"[a-fA-F0-9]{40}", revision) or type(limit) is not int or limit < 1:
        raise ValueError("full immutable SHA and positive limit required")
    commits = _git(repo, "log", "--first-parent", "-n", str(limit),
                   "--format=%H %ct", revision, "--", ARTIFACT).decode().splitlines()
    if not commits:
        raise ValueError("no first-sample publications")
    for line in reversed(commits):
        commit, seconds = line.split()
        changed = set(_git(repo, "diff-tree", "--root", "--no-commit-id", "--name-only",
                           "-r", commit).decode().splitlines())
        if (not {ARTIFACT, REPORT, STATE}.issubset(changed)
                or not changed.issubset({ARTIFACT, REPORT, STATE} | OPTIONAL_PUBLICATION_FILES)):
            raise ValueError("first-sample publication is not an atomic report/state commit")
        artifact = _json_at(repo, commit, ARTIFACT)
        report = _json_at(repo, commit, REPORT)
        source_state = _unpack_state(_git(repo, "show", f"{commit}:{STATE}"))
        sampled_state = source_state.get(STATE_KEY)
        if (not isinstance(sampled_state, dict)
                or sampled_state.get("artifactBlob") != _git(
                    repo, "rev-parse", f"{commit}:{ARTIFACT}").decode().strip()):
            raise ValueError("first-sample artifact is not bound to its publication state")
        yield commit, int(seconds) * 1000, artifact, report, source_state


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
    if c is None or ident in c["duplicateIds"] or ident in c["staleAssets"]:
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
    if c is None or c.get("duplicateRanks"):
        return None
    rows = _assets_by_id(report).get(ident, [])
    if len(rows) != 1 or rows[0].get("rank") != assessment.get("rank"):
        return None
    if not valid_rank(rows[0], observed, published):
        return None
    ranks = [row.get("rank") for row in report.get("assets", []) if isinstance(row, dict)]
    if ranks.count(assessment.get("rank")) != 1:
        return None
    bar = _direct_bar(report, published, ident, route)
    if bar is None or bar.end != bar_end:
        return None
    observations = source_state.get("observations", {})
    series = observations.get("series", {}).get(ident) if isinstance(observations, dict) else None
    bars = state_bars(series, bar, observed)
    raw_match = (assessment.get("decision") or {}).get("rawMatch")
    replayed = classify(bars[-13:]) if bars is not None else None
    if type(raw_match) is not bool or replayed not in (True, False) or replayed != raw_match:
        return None
    return ident, route, bar


def _cached_bars(source_state, ident, route, ends):
    sampled = source_state.get(STATE_KEY, {})
    result = {}
    if not isinstance(sampled, dict):
        return result
    for row in sampled.get("barEvidence", []):
        if not isinstance(row, list) or len(row) != 5:
            continue
        asset, exchange, pair, end, values = row
        if asset != ident or (exchange, pair) != route or type(end) is not int or end not in ends:
            continue
        if values is None:
            result[end] = None
        elif (isinstance(values, list) and len(values) == 3
              and all(type(value) in (int, float) and math.isfinite(value) for value in values)
              and values[0] > 0 and values[1] > 0 and values[2] >= 0):
            value = (values[0], values[1], values[2])
            if end in result and result[end] != value:
                result[end] = None
            else:
                result[end] = value
    return result


def _outcome(record, publications, cutoff_ms):
    first = (record["publicationAtMs"] // STEP + 1) * STEP
    ends = list(range(first, record["publicationAtMs"] + HOUR + 1, STEP))
    expected = set(ends)
    direct, conflicts = {}, set()
    miss_available_at = conflict_at = None
    cached_complete = None
    cached_conflict = False
    ident, route = record["id"], (record["route"]["exchange"], record["route"]["symbol"])
    for commit, published, artifact, report, source_state in publications:
        if published <= record["publicationAtMs"]:
            continue
        bar = _direct_bar(report, published, ident, route)
        if bar is not None and bar.end in expected:
            value = (bar.open, bar.close, bar.volume)
            if bar.end in direct and direct[bar.end] != value:
                conflicts.add(bar.end)
                conflict_at = conflict_at or published
            else:
                direct[bar.end] = value
        cache = _cached_bars(source_state, ident, route, expected)
        if any(value is None for value in cache.values()):
            cached_conflict = True
        if cached_complete is None and all(end in cache and cache[end] is not None for end in ends):
            cached_complete = {
                "status": ("hit" if any(cache[end][1] / record["referenceClose"] >= 1.10
                                        for end in ends) else "miss"),
                "firstCompleteEvidence": {
                    "commit": commit, "availableAtMs": published,
                    "windowCloses": len(ends),
                },
                "label": "delayed_cached_research_only",
            }
        if (miss_available_at is None and published >= record["publicationAtMs"] + HOUR
                and all(end in direct for end in ends) and not conflicts):
            miss_available_at = published

    conflict = bool(conflicts)
    hit_end = next((end for end in ends if end in direct and direct[end] is not None
                    and direct[end][1] / record["referenceClose"] >= 1.10), None)
    if conflict:
        status = "conflicted"
    elif hit_end is not None:
        status = "hit"
    elif cutoff_ms < record["publicationAtMs"] + HOUR:
        status = "immature"
    elif any(end not in direct for end in ends):
        status = "incomplete"
    else:
        status = "miss"
    record.update({
        "outcomeStatus": status,
        "outcomeWindow": {"startsAfterMs": record["publicationAtMs"],
                          "firstCloseMs": ends[0] if ends else None,
                          "lastCloseMs": ends[-1] if ends else None,
                          "expectedStrictFiveMinuteCloses": len(ends)},
        "directCoverage": {
            "observedCloses": len(set(direct) - conflicts),
            "missingCloses": [end for end in ends if end not in direct],
            "conflictingCloses": sorted(conflicts),
        },
        "outcomeWindowEndsAtMs": record["publicationAtMs"] + HOUR,
        "outcomeEvaluationCutoffAtMs": cutoff_ms,
        "outcomeAvailableAtMs": None,
        "hitAtMs": hit_end,
        "delayedResearchEvidence": (cached_complete if cached_complete is not None else {
            "status": "conflicted" if cached_conflict else "incomplete",
            "firstCompleteEvidence": None,
            "label": "delayed_cached_research_only",
        }),
    })
    if status == "conflicted":
        record["outcomeAvailableAtMs"] = conflict_at
    elif hit_end is not None:
        hit_commit = next((commit for commit, published, _, report, _ in publications
                           if published > record["publicationAtMs"]
                           and (bar := _direct_bar(report, published, ident, route)) is not None
                           and bar.end == hit_end and bar.close / record["referenceClose"] >= 1.10), None)
        record["outcomeAvailableAtMs"] = next(
            (published for _, published, _, report, _ in publications
             if published > record["publicationAtMs"]
             and (bar := _direct_bar(report, published, ident, route)) is not None
             and bar.end == hit_end and bar.close / record["referenceClose"] >= 1.10), None)
        record["hitEvidenceCommit"] = hit_commit
    elif status == "miss":
        record["outcomeAvailableAtMs"] = miss_available_at


def study(publications):
    publications = list(publications)
    if not publications:
        raise ValueError("no first-sample publications")
    publications.sort(key=lambda item: item[1])
    origins = {item[0]: item for item in publications}
    cutoff_ms = publications[-1][1]
    records, seen = [], set()
    for commit, committed_ms, artifact, report, _ in publications:
        previous = artifact.get("previousAssessment")
        if not isinstance(previous, dict) or previous.get("status") not in ("no_match", "confirmed"):
            continue
        available = previous.get("firstAvailable")
        if not isinstance(available, dict):
            continue
        origin_sha = available.get("commit")
        origin = origins.get(origin_sha)
        if origin is None or origin_sha in seen:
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
            if (available.get("availableAtMs") != source_published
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
        })
    for record in records:
        _outcome(record, publications, cutoff_ms)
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
            "delayedCachedComplete": sum(
                item["delayedResearchEvidence"]["firstCompleteEvidence"] is not None
                for item in rows),
        }
        counts["resolvedDenominator"] = counts["hitsAtLeast10Pct"] + counts["misses"]
        counts["hitRate"] = (counts["hitsAtLeast10Pct"] / counts["resolvedDenominator"]
                             if counts["resolvedDenominator"] else None)
        counters[band] = counts
    return {
        "protocol": "first-sample-outcomes-v1",
        "classifierCommit": "98f3b8cd3e36131eca033b3232ca37e74e6f0ea4",
        "publications": len(publications),
        "firstPublicationCommit": publications[0][0],
        "lastPublicationCommit": publications[-1][0],
        "outcomeCutoffMs": cutoff_ms,
        "rankBands": counters,
        "coverage": {
            "pairedPostActivationPublications": len(publications),
            "screenedAssessments": len(records),
            "unresolved": sum(item["outcomeStatus"] in
                              ("immature", "incomplete", "conflicted") for item in records),
            "overlappingWindowsAreIndependentEvents": False,
            "outcomeRule": "Any strict subsequent 5-minute close >= 110% of reference close "
                           "within 60 minutes; otherwise require all 12 closes and maturity.",
        },
        "assessments": records,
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
