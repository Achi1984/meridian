"""Offline paired replay of the frozen breakout rule and sustained momentum."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from statistics import median
import json
import math
import re
import sys

import altcoin_sampled_history as frozen

HOUR = 60 * 60_000
RULE_PUBLISHED_AT = "2026-12-03T10:13:35Z"
DEVELOPMENT_EXCLUSIONS = frozenset({"algorand"})


def btc_endpoints(asset_bars, btc_bars):
    """Get both exact close times on the asset's exchange, without interpolation."""
    if len(asset_bars) != 13 or any(bar is None for bar in asset_bars):
        return None
    start, end = asset_bars[-7].end, asset_bars[-1].end
    venue = asset_bars[-1].market[0]
    pair = "BTC-USDT" if venue == "okx" else "BTCUSDT" if venue == "binance" else None
    route = (venue, pair, "BTC", "USDT")
    found = {}
    for bar in btc_bars:
        if bar is None or bar.end not in (start, end):
            continue
        if (bar.end in found or bar.market != route or not math.isfinite(bar.close)
                or bar.close <= 0):
            return None
        found[bar.end] = bar
    if start not in found or end not in found:
        return None
    return found[start], found[end]


def challenger(bars, btc_bars):
    """Evaluate the fixed pattern with exact comparisons on published decimals."""
    endpoints = btc_endpoints(bars, btc_bars)
    if endpoints is None:
        return None
    current = bars[-1]
    if any(bar.end != current.end - frozen.STEP * (12 - index)
           or bar.market != current.market or bar.market[-1] != "USDT"
           or not all(math.isfinite(value) and value > 0 for value in (bar.open, bar.close))
           or not math.isfinite(bar.volume) or bar.volume < 0
           for index, bar in enumerate(bars)):
        return None
    volumes = [Fraction(str(bar.volume)) for bar in bars]
    positive_prior = [volume for volume in volumes[:-3] if volume > 0]
    if len(positive_prior) < 9:
        return None
    asset_ratio = Fraction(str(current.close)) / Fraction(str(bars[-7].close))
    btc_ratio = Fraction(str(endpoints[1].close)) / Fraction(str(endpoints[0].close))
    rises = sum(bars[i].close > bars[i - 1].close for i in range(7, 13))
    return (rises >= 4 and 102 <= 100 * asset_ratio <= 106
            and 100 * (asset_ratio - btc_ratio) >= 1
            and 10 * median(volumes[-3:]) >= 13 * median(positive_prior[-9:]))


def warning_for(ident, raw_match, published, last_warning):
    if not raw_match:
        return False
    if ident not in last_warning or published - last_warning[ident] >= HOUR:
        last_warning[ident] = published
        return True
    return False


def _publication_context(report, state, published):
    try:
        observed = frozen.millis(report["observedAt"])
        slot = report["publicationSlotMs"]
        state_ok = (
            isinstance(state, dict) and state["updatedAt"] == report["observedAt"]
            and type(slot) is int and state["publicationSlotMs"] == slot
            and slot % frozen.STEP == 0 and slot <= observed <= published
            and isinstance(state["observations"], dict)
            and isinstance(state["observations"].get("series"), dict))
        observations = state["observations"] if state_ok else {}
        return observed, slot, state_ok, observations
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return 0, None, False, {}


def _validate_rank_conflict_manifest(report, coverage, assets):
    """Return a proven set of conflicted identities, or fail closed with None."""
    manifest = coverage.get("conflictManifest") if isinstance(coverage, dict) else None
    if not isinstance(manifest, dict):
        return None
    try:
        if (set(manifest) != {"format", "schemaVersion", "complete", "source",
                              "pageCount", "rawRowCount", "maxRows", "rows",
                              "duplicateIds", "duplicateRanks", "duplicateSymbols",
                              "legacyDuplicateIds", "outOfScope"}
                or manifest.get("format") != "meridian-spot-rank-conflicts-v1"
                or type(manifest.get("schemaVersion")) is not int
                or manifest["schemaVersion"] != 1
                or manifest.get("complete") is not True
                or manifest.get("source") != "coingecko-markets-pages"
                or type(manifest.get("pageCount")) is not int or manifest["pageCount"] != 4
                or type(manifest.get("rawRowCount")) is not int
                or manifest["rawRowCount"] != 1000
                or type(manifest.get("maxRows")) is not int or manifest["maxRows"] != 1000
                or not isinstance(manifest.get("rows"), list)
                or len(manifest["rows"]) > manifest["maxRows"]):
            return None
        from spot_discovery import CONFLICT_MANIFEST_MAX_BYTES
        if len(json.dumps(manifest, separators=(",", ":"), ensure_ascii=True)) > CONFLICT_MANIFEST_MAX_BYTES:
            return None
        pages = coverage.get("pages")
        if not isinstance(pages, list) or len(pages) != 4:
            return None

        for index, page in enumerate(pages):
            if (not isinstance(page, dict) or page.get("page") != index + 1
                    or page.get("expectedCount") != 250 or page.get("count") != 250
                    or page.get("received") != 250 or type(page.get("accepted")) is not int
                    or page.get("error") is not None
                    or page.get("schemaDiagnostic") is not None
                    or page.get("status") not in ("ok", "stale")):
                return None

        rows = manifest["rows"]
        previous = (0, -1)
        positions = set()
        by_id, by_rank, by_symbol = Counter(), Counter(), Counter()
        for row in rows:
            if (not isinstance(row, dict)
                    or set(row) != {"page", "index", "id", "rank", "symbol",
                                    "conflicts", "legacyDuplicate"}
                    or type(row.get("page")) is not int or not 1 <= row["page"] <= 4
                    or type(row.get("index")) is not int or not 0 <= row["index"] < 250
                    or not isinstance(row.get("id"), str)
                    or re.fullmatch(r"[a-z0-9-]+", row["id"]) is None
                    or type(row.get("rank")) is not int or not 1 <= row["rank"] <= 1000
                    or not isinstance(row.get("symbol"), str) or not row["symbol"].strip()
                    or not isinstance(row.get("conflicts"), list)
                    or type(row.get("legacyDuplicate")) is not bool):
                return None
            position = (row["page"], row["index"])
            if position in positions or position <= previous:
                return None
            positions.add(position)
            previous = position
            by_id[row["id"]] += 1
            by_rank[row["rank"]] += 1
            by_symbol[row["symbol"].lower()] += 1

        outside = manifest["outOfScope"]
        if not isinstance(outside, list) or len(outside) + len(rows) > 1000:
            return None
        outside_pages, outside_ids, outside_symbols = Counter(), set(), set()
        for row in outside:
            if (not isinstance(row, dict) or set(row) != {"page", "index", "id", "rank", "symbol"}
                    or type(row["page"]) is not int or not 1 <= row["page"] <= 4
                    or type(row["index"]) is not int or not 0 <= row["index"] < 250
                    or not isinstance(row["id"], str) or not re.fullmatch(r"[a-z0-9-]+", row["id"])
                    or not isinstance(row["symbol"], str) or not row["symbol"].strip()
                    or not (row["rank"] is None or type(row["rank"]) is int and row["rank"] > 1000)):
                return None
            coord = (row["page"], row["index"])
            if coord in positions:
                return None
            positions.add(coord)
            outside_pages[row["page"]] += 1
            outside_ids.add(row["id"])
            outside_symbols.add(row["symbol"].lower())

        expected_duplicate_ids = sorted(ident for ident, count in by_id.items() if count > 1)
        expected_duplicate_ranks = sorted(rank for rank, count in by_rank.items() if count > 1)
        symbol_groups = {}
        for row in rows:
            symbol = row["symbol"].lower()
            if by_symbol[symbol] > 1:
                symbol_groups.setdefault(symbol, [])
                if row["id"] not in symbol_groups[symbol]:
                    symbol_groups[symbol].append(row["id"])
        if (manifest.get("duplicateIds") != expected_duplicate_ids
                or manifest.get("duplicateRanks") != expected_duplicate_ranks
                or manifest.get("duplicateSymbols") != symbol_groups):
            return None

        expected_legacy, seen_ids, seen_ranks = [], set(), set()
        rejected_by_page = Counter()
        for row in rows:
            rejected = row["id"] in seen_ids or row["rank"] in seen_ranks
            if row["legacyDuplicate"] is not rejected:
                return None
            if rejected:
                expected_legacy.append(row["id"])
                rejected_by_page[row["page"]] += 1
            else:
                seen_ids.add(row["id"])
                seen_ranks.add(row["rank"])
            conflicts = []
            if by_id[row["id"]] > 1:
                conflicts.append("id")
            if by_rank[row["rank"]] > 1:
                conflicts.append("rank")
            if by_symbol[row["symbol"].lower()] > 1:
                conflicts.append("symbol")
            if row["conflicts"] != conflicts or not conflicts:
                return None
        if (manifest.get("legacyDuplicateIds") != expected_legacy
                or coverage.get("duplicateIds") != expected_legacy
                or coverage.get("duplicateRanks") != expected_duplicate_ranks):
            return None
        for index, page in enumerate(pages):
            if page["accepted"] != 250 - rejected_by_page[index + 1] - outside_pages[index + 1]:
                return None

        if (len(assets) != sum(page["accepted"] for page in pages)
                or coverage.get("uniqueAssets") != len(assets)):
            return None
        rank_coverage = coverage.get("rankCoverage")
        if (rank_coverage is not None
                and (not isinstance(rank_coverage, dict)
                     or rank_coverage.get("observedAssets") != len(assets)
                     or rank_coverage.get("status") not in ("complete", "partial")
                     or (rank_coverage.get("status") == "complete" and len(assets) != 1000))):
            return None
        retained_symbols = {}
        retained_ids, retained_ranks = set(), set()
        for asset in assets:
            if (not isinstance(asset, dict) or not isinstance(asset.get("id"), str)
                    or re.fullmatch(r"[a-z0-9-]+", asset["id"]) is None
                    or type(asset.get("rank")) is not int or not 1 <= asset["rank"] <= 1000
                    or not isinstance(asset.get("symbol"), str) or not asset["symbol"].strip()):
                return None
            if asset["id"] in retained_ids or asset.get("rank") in retained_ranks:
                return None
            retained_ids.add(asset["id"])
            retained_ranks.add(asset.get("rank"))
            retained_symbols.setdefault(asset["symbol"].lower(), []).append(asset["id"])
        retained_symbols = {
            symbol: sorted(ids) for symbol, ids in retained_symbols.items() if len(ids) > 1
        }
        diagnostic_symbols = coverage.get("duplicateSymbols")
        if (not isinstance(diagnostic_symbols, dict)
                or not all(isinstance(symbol, str) and isinstance(ids, list)
                           and all(isinstance(ident, str) for ident in ids)
                           for symbol, ids in diagnostic_symbols.items())
                or {symbol: sorted(ids) for symbol, ids in diagnostic_symbols.items()}
                != retained_symbols):
            return None

        retained_tuples = {(a["id"], a["rank"], a["symbol"]) for a in assets}
        if any((row["id"], row["rank"], row["symbol"]) not in retained_tuples
               for row in rows if not row["legacyDuplicate"]):
            return None
        if any(symbol not in symbol_groups or not set(ids) <= set(symbol_groups[symbol])
               for symbol, ids in retained_symbols.items()):
            return None
        # A dropped row may claim an otherwise unique published symbol.
        # Reconstruct symbol groups from the retained population plus discarded rows.
        all_symbols = Counter(asset["symbol"].lower() for asset in assets)
        all_symbols.update(row["symbol"].lower() for row in rows if row["legacyDuplicate"])
        if {s for s, n in all_symbols.items() if n > 1} != set(symbol_groups):
            return None

        affected_ids = set(manifest["duplicateIds"])
        affected_ranks = set(manifest["duplicateRanks"])
        affected_symbols = set(symbol_groups)
        manifest_ids = {row["id"] for row in rows}
        conflict_tuples = {
            (row["id"], row["rank"], row["symbol"])
            for row in rows
        }
        for asset in assets:
            rank = asset.get("rank")
            symbol = asset.get("symbol")
            affected = (asset["id"] in manifest_ids or asset["id"] in affected_ids
                        or rank in affected_ranks
                        or isinstance(symbol, str) and symbol.lower() in affected_symbols)
            if affected and (asset["id"], rank, symbol) not in conflict_tuples:
                return None
        return {
            "ids": affected_ids | outside_ids,
            "ranks": affected_ranks,
            "symbols": affected_symbols | outside_symbols,
            "rows": rows,
        }
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return None


def _manifest_affects(proof, ident, rank, symbol):
    return bool(proof and (
        ident in proof["ids"] or rank in proof["ranks"]
        or isinstance(symbol, str) and symbol.lower() in proof["symbols"]
    ))


def _row_key(record):
    return record.get("commit"), record.get("id")


def _unpaired_frozen_diagnostic(result):
    rows = [
        row for row in result["decisionRecords"]
        if row.get("classifierEligible") and type(row.get("rank")) is int
        and row["rank"] <= 100 and row.get("id") not in DEVELOPMENT_EXCLUSIONS
    ]
    outcomes = Counter(row.get("outcomeStatus") or "unknown" for row in rows)
    warnings = [row for row in rows if row.get("warning")]
    return {
        "scope": "top-100 frozen-classifier rows without the shared BTC eligibility requirement",
        "pairedComparison": False,
        "eligibleDenominator": len(rows),
        "rawMatches": sum(row.get("rawMatch") is True for row in rows),
        "warnings": len(warnings),
        "cooldownSuppressed": sum(row.get("decisionStatus") == "cooldown" for row in rows),
        "matureHits": outcomes["hit"],
        "matureMisses": outcomes["miss"],
        "unknownOutcomes": sum(
            count for status, count in outcomes.items() if status not in ("hit", "miss")),
        "falsePositives": sum(row.get("outcomeStatus") == "miss" for row in warnings),
        "warningsWithUnknownOutcome": sum(
            row.get("outcomeStatus") not in ("hit", "miss") for row in warnings),
        "rows": [{
            key: row.get(key) for key in (
                "id", "rank", "commit", "publishedMs", "rawMatch",
                "decisionStatus", "outcomeStatus", "hitAtMs",
                "hitPublicationMs", "hitPublicationCommit")
        } for row in rows],
        "warningRows": [{
            key: row.get(key) for key in (
                "id", "rank", "commit", "publishedMs", "rawMatch",
                "outcomeStatus", "hitAtMs", "hitPublicationMs",
                "hitPublicationCommit")
        } for row in warnings]
    }


def _btc_history(rows, coverage, rank_ambiguous, observed, published,
                 state_ok, observations):
    entries = rows.get("bitcoin", [])
    if (not state_ok or coverage is None or rank_ambiguous or len(entries) != 1
            or "bitcoin" in coverage["duplicateIds"]
            or "bitcoin" in coverage["staleAssets"]):
        return None
    asset = entries[0]
    if (not frozen.valid_rank(asset, observed, published) or asset.get("rank") > 100
            or asset.get("symbol", "").upper() != "BTC"
            or "btc" in coverage["duplicateSymbols"]):
        return None
    bar = frozen.extract(asset, observed, published)
    if bar is None:
        return None
    route_ids = set()
    for ident, candidates in rows.items():
        for candidate in candidates:
            try:
                market = candidate["intervals"]["market"]
                if (market["exchange"], market["symbol"]) == bar.market[:2]:
                    route_ids.add(ident)
            except (KeyError, TypeError):
                continue
    if route_ids != {"bitcoin"}:
        return None
    history = frozen.state_bars(
        observations.get("series", {}).get("bitcoin"), bar, observed)
    if history is None or len(history) < 2:
        return None
    return history


def _outcome_counts(rows):
    counts = Counter({
        "rawMatches": 0, "warnings": 0, "cooldownSuppressed": 0,
        "matureOutcomes": 0, "unknownOutcomes": 0,
        "positiveWindows": 0, "negativeWindows": 0,
        "falsePositives": 0, "warningsWithUnknownOutcome": 0,
        "missedEvents": 0, "events": 0, "warnedEvents": 0
    })
    warnings = []
    for row in rows:
        if row["decision"] == "warning":
            outcome = row["outcomeStatus"] or "unknown"
            counts["warnings"] += 1
            counts["warning_" + outcome] += 1
            if outcome == "miss":
                counts["falsePositives"] += 1
            if outcome not in ("hit", "miss"):
                counts["warningsWithUnknownOutcome"] += 1
            warnings.append(row)
        if row["rawMatch"]:
            counts["rawMatches"] += 1
        if row["decision"] == "cooldown":
            counts["cooldownSuppressed"] += 1
        if row["outcomeStatus"] in ("hit", "miss"):
            counts["matureOutcomes"] += 1
        else:
            counts["unknownOutcomes"] += 1
        if row["outcomeStatus"] == "hit":
            counts["positiveWindows"] += 1
        elif row["outcomeStatus"] == "miss":
            counts["negativeWindows"] += 1
    return counts, warnings


def _episodes(rows):
    positive = defaultdict(list)
    for row in rows:
        if row["outcomeStatus"] == "hit":
            positive[(row["id"], tuple(row["route"]))].append(row)
    episodes = []
    for (ident, route), items in sorted(positive.items()):
        group = []
        end = None
        for row in sorted(items, key=lambda item: (item["publishedMs"], item["hitAtMs"])):
            if group and row["publishedMs"] > end:
                episodes.append(_episode(ident, route, group))
                group = []
            group.append(row)
            end = max(end, row["publishedMs"] + HOUR) if len(group) > 1 else row["publishedMs"] + HOUR
        if group:
            episodes.append(_episode(ident, route, group))
    return episodes


def _episode(ident, route, rows):
    onset = min(row["hitAtMs"] for row in rows)
    alerts = [row for row in rows
              if row["decision"] == "warning" and row["publishedMs"] < onset]
    first = min(alerts, key=lambda row: row["publishedMs"]) if alerts else None
    return {
        "id": ident,
        "route": list(route),
        "positiveWindows": len(rows),
        "firstPublicationMs": min(row["publishedMs"] for row in rows),
        "onsetMs": onset,
        "warningPublicationMs": first["publishedMs"] if first else None,
        "warningCommit": first["commit"] if first else None,
        "leadTimeMs": onset - first["publishedMs"] if first else None,
        "missed": first is None
    }


def study(publications, rule_published_at=RULE_PUBLISHED_AT):
    # CLI supplies a repeatable factory so compressed snapshots are streamed twice.
    if callable(publications):
        replay = publications
    else:
        saved = list(publications)
        replay = lambda: iter(saved)
    frozen_result = frozen.study(replay())
    rule_time = frozen.millis(rule_published_at)

    def selective_frozen_replay():
        for sha, published, report, state in replay():
            assets = report.get("assets", []) if isinstance(report, dict) else []
            coverage = frozen.coverage(report)
            proof = _validate_rank_conflict_manifest(report, coverage, assets)
            if proof is None:
                yield sha, published, report, state
                continue
            affected_ids = {a["id"] for a in assets
                            if _manifest_affects(proof, a["id"], a["rank"], a["symbol"])}
            filtered_report = dict(report)
            filtered_coverage = dict(coverage)
            # Keep all assets for the unfiltered market-route ownership census.
            # The frozen reader skips every rejected ID both for decisions and labels.
            filtered_coverage.update(duplicateIds=[], duplicateRanks=[],
                                     staleAssets=sorted(set(coverage["staleAssets"]) | affected_ids))
            filtered_report["coverage"] = filtered_coverage
            yield sha, published, filtered_report, state

    paired_frozen_result = frozen.study(selective_frozen_replay())
    decisions = {_row_key(row): row for row in paired_frozen_result["decisionRecords"]}
    counts = Counter()
    exclusions = Counter()
    rows_out = []
    arms = {"frozenBreakout": [], "sustainedMomentum": []}
    last_warning = {name: {} for name in arms}
    prospective = []
    publication_coverage = []

    for sha, published, report, state in replay():
        if published > rule_time:
            prospective.append((sha, published))
        coverage = frozen.coverage(report)
        assets = defaultdict(list)
        for asset in report.get("assets", []):
            ident = asset.get("id")
            if isinstance(ident, str) and ident:
                assets[ident].append(asset)
        rank_counts = Counter(
            asset.get("rank") for values in assets.values() for asset in values
            if type(asset.get("rank")) is int)
        rank_ambiguous = (coverage is None or bool(coverage["duplicateIds"])
                          or bool(coverage.get("duplicateRanks"))
                          or any(count > 1 for count in rank_counts.values()))
        conflict_proof = _validate_rank_conflict_manifest(
            report, coverage, report.get("assets", []))
        conflict_manifest_status = (
            "complete" if conflict_proof is not None
            else "untrusted" if isinstance(report.get("coverage"), dict)
            and "conflictManifest" in report["coverage"] else "absent")
        btc_entries = assets.get("bitcoin", [])
        btc_rank = btc_entries[0].get("rank") if len(btc_entries) == 1 else None
        btc_symbol = btc_entries[0].get("symbol") if len(btc_entries) == 1 else None
        btc_rank_ambiguous = (
            rank_ambiguous if conflict_proof is None else
            _manifest_affects(conflict_proof, "bitcoin", btc_rank, btc_symbol))
        observed, slot, state_ok, observations = _publication_context(
            report, state, published)
        btc_bars = _btc_history(assets, coverage, btc_rank_ambiguous, observed, published,
                                state_ok, observations)
        counts["publications"] += 1
        counts["reportedAssets"] += len(report.get("assets", []))
        counts["btcEvidencePublications"] += int(btc_bars is not None)
        unknown_ranks = sum(type(asset.get("rank")) is not int
                            for asset in report.get("assets", []))
        outside_top100 = sum(type(asset.get("rank")) is int and asset["rank"] > 100
                             for asset in report.get("assets", []))
        counts["unrankedAssetRows"] += unknown_ranks
        counts["outsideTop100Rows"] += outside_top100
        counts["rankAmbiguousPublications"] += int(rank_ambiguous)
        publication_coverage.append({
            "commit": sha,
            "publishedMs": published,
            "report": sha + ":spot-discovery.json",
            "state": sha + ":spot-discovery-state.json.gz" if state_ok else None,
            "reportedAssetRows": len(report.get("assets", [])),
            "reportedTop100Rows": sum(
                type(asset.get("rank")) is int and asset["rank"] <= 100
                for asset in report.get("assets", [])),
            "unrankedAssetRows": unknown_ranks,
            "outsideTop100Rows": outside_top100,
            "rankAmbiguous": rank_ambiguous,
            "conflictManifestStatus": conflict_manifest_status,
            "affectedConflictRows": (len(conflict_proof["rows"])
                                     if conflict_proof is not None else None),
            "synchronizedBtcHistory": btc_bars is not None
        })

        for ident, entries in assets.items():
            rank = entries[0].get("rank")
            if type(rank) is not int or rank > 100:
                continue
            counts["top100Rows"] += 1
            key = (sha, ident)
            baseline = decisions.get(key)
            row = {
                "id": ident, "rank": rank, "commit": sha,
                "duplicateCount": len(entries),
                "publishedMs": published, "observedAtMs": observed,
                "report": sha + ":spot-discovery.json",
                "state": sha + ":spot-discovery-state.json.gz",
                "evidenceClass": "archived_same_commit_publication",
                "status": "unknown", "reason": None
            }
            if baseline and ident not in DEVELOPMENT_EXCLUSIONS:
                row.update(
                    frozenDiagnosticRawMatch=baseline.get("rawMatch"),
                    frozenDiagnosticDecision=baseline.get("decisionStatus"),
                    frozenDiagnosticOutcome=baseline.get("outcomeStatus"))
            if len(entries) != 1:
                row["reason"] = "duplicate_canonical_id"
            elif ident in DEVELOPMENT_EXCLUSIONS:
                row.update(status="excluded", reason="known_development_example")
            elif ident in frozen.EXCLUDED_IDS:
                row.update(status="excluded", reason="fixed_peg_or_wrapper_exclusion")
            elif ((rank_ambiguous if conflict_proof is None else
                   _manifest_affects(conflict_proof, ident, rank, entries[0].get("symbol")))
                  or not frozen.valid_rank(entries[0], observed, published)):
                row["reason"] = "rank_unverified_or_ambiguous"
            elif baseline is None or not baseline.get("classifierEligible"):
                row["reason"] = (baseline or {}).get("reason") or "frozen_history_unavailable"
            elif btc_bars is None:
                row["reason"] = "synchronized_verified_btc_history_unavailable"
            else:
                asset = entries[0]
                bar = frozen.extract(asset, observed, published)
                asset_bars = frozen.state_bars(
                    observations.get("series", {}).get(ident), bar, observed) if bar else None
                if asset_bars is None or len(asset_bars) < 13:
                    row["reason"] = "same_commit_13_bar_history_unavailable"
                else:
                    asset_bars = asset_bars[-13:]
                    btc_window = btc_endpoints(asset_bars, btc_bars)
                    if btc_window is None:
                        row["reason"] = "btc_route_or_bar_times_not_synchronized"
                    else:
                        matched = challenger(asset_bars, btc_window)
                        if matched is None:
                            row["reason"] = "challenger_inputs_incomplete"
                        else:
                            row.update(
                                status="eligible",
                                reason=None,
                                route=list(asset_bars[-1].market[:2]),
                                btcRoute=list(btc_window[-1].market[:2]),
                                barEndMs=asset_bars[-1].end,
                                frozenRawMatch=bool(baseline["rawMatch"]),
                                challengerRawMatch=matched,
                                outcomeStatus=baseline.get("outcomeStatus"),
                                hitAtMs=baseline.get("hitAtMs"),
                                hitPublicationMs=baseline.get("hitPublicationMs"),
                                hitPublicationCommit=baseline.get("hitPublicationCommit"),
                                outcomeEvidence=baseline.get("outcomeStatus"),
                                evaluationMode="retrospective_replay",
                                publicationStatus="real_git_publication",
                                stateEvidence="same_commit_published_state")
            if row["status"] != "eligible":
                exclusions[row["reason"]] += 1
                rows_out.append(row)
                continue

            counts["pairedEligibleRows"] += 1
            rows_out.append(row)
            for name, raw_key in (("frozenBreakout", "frozenRawMatch"),
                                  ("sustainedMomentum", "challengerRawMatch")):
                raw = row[raw_key]
                warning = warning_for(ident, raw, published, last_warning[name])
                decision = "warning" if warning else "cooldown" if raw else "no_match"
                arms[name].append({
                    **row, "decision": decision,
                    "rawMatch": raw
                })

    if not publication_coverage:
        raise ValueError("no archived publications")
    arm_results = {}
    holdout = {}
    counts["pairedEligibleRows"] += 0
    if any(len(arm_rows) != counts["pairedEligibleRows"] for arm_rows in arms.values()):
        raise ValueError("paired arms do not share the eligible denominator")
    for name, arm_rows in arms.items():
        holdout_rows = []
        holdout_cooldown = {}
        for row in arm_rows:
            if row["publishedMs"] <= rule_time:
                continue
            warn = warning_for(row["id"], row["rawMatch"], row["publishedMs"], holdout_cooldown)
            decision = "warning" if warn else "cooldown" if row["rawMatch"] else "no_match"
            holdout_rows.append({**row, "decision": decision})
        holdout_metrics, _ = _outcome_counts(holdout_rows)
        episodes_after_freeze = _episodes(holdout_rows)
        holdout_metrics.update({"eligibleDenominator": len(holdout_rows),
                                "events": len(episodes_after_freeze),
                                "warnedEvents": sum(not e["missed"] for e in episodes_after_freeze),
                                "missedEvents": sum(e["missed"] for e in episodes_after_freeze)})
        holdout[name] = dict(holdout_metrics)
        metrics, warnings = _outcome_counts(arm_rows)
        episodes = _episodes(arm_rows)
        metrics["eligibleDenominator"] = len(arm_rows)
        metrics["missedEvents"] = sum(episode["missed"] for episode in episodes)
        metrics["events"] = len(episodes)
        metrics["warnedEvents"] = len(episodes) - metrics["missedEvents"]
        metrics["matureHits"] = metrics["positiveWindows"]
        metrics["matureMisses"] = metrics["negativeWindows"]
        leads = [episode["leadTimeMs"] for episode in episodes
                 if episode["leadTimeMs"] is not None]
        arm_results[name] = {
            "metrics": dict(metrics),
            "meanLeadTimeMs": sum(leads) / len(leads) if leads else None,
            "episodes": episodes,
            "decisions": [{
                key: row.get(key) for key in (
                    "id", "rank", "commit", "publishedMs", "route",
                    "rawMatch", "decision", "outcomeStatus", "hitAtMs",
                    "hitPublicationMs", "hitPublicationCommit")
            } for row in arm_rows],
            "warnings": [{
                key: row.get(key) for key in (
                    "id", "rank", "commit", "publishedMs", "route",
                    "rawMatch", "decision", "outcomeStatus", "hitAtMs",
                    "hitPublicationMs", "hitPublicationCommit")
            } for row in warnings]
        }

    return {
        "protocol": "top100-sustained-momentum-paired-replay-v1",
        "source": "first-parent spot-discovery publications with copublished state",
        "replayMode": "retrospective_replay_of_real_git_publications",
        "sourceRevision": publication_coverage[-1]["commit"],
        "window": {
            "fromCommit": publication_coverage[0]["commit"],
            "toCommit": publication_coverage[-1]["commit"],
            "firstPublicationMs": publication_coverage[0]["publishedMs"],
            "lastPublicationMs": publication_coverage[-1]["publishedMs"],
            "publicationCount": len(publication_coverage)
        },
        "rule": {
            "publishedAt": rule_published_at,
            "parametersTuned": False,
            "challenger": {
                "historyBars": 13,
                "positiveCloseTransitionsMinimum": 4,
                "transitionWindow": 6,
                "returnWindowMinutes": 30,
                "assetReturnPctInclusive": [2, 6],
                "btcExcessReturnPercentagePointsMinimum": 1,
                "volumeRecentBars": 3,
                "volumeBaselinePositiveBars": 9,
                "volumeRatioMinimum": 1.3,
                "cooldownMs": HOUR
            },
            "frozenClassifierCommit": frozen.CLASSIFIER_COMMIT,
            "frozenClassifierUnchanged": True,
            "evaluationRows": "intersection with verified synchronized BTC; both arms share each row",
            "overlappingEpisodeTreatment": "merge touching or overlapping one-hour positive windows per ID and route",
            "outcomeDefinition": {
                "thresholdPct": 10,
                "horizonMinutes": 60,
                "requiresEverySubsequentFiveMinutePublication": True
            },
            "developmentExampleExcluded": sorted(DEVELOPMENT_EXCLUSIONS)
        },
        "limitations": [
            "The fixed peg/wrapper exclusions are not a complete point-in-time non-peg taxonomy.",
            "A retrospective replay of a publication is not prospective validation.",
            "Git publication proves archived availability, not that an alert was delivered to an operator.",
            "BTC observations must be verified, same-exchange, same-route and synchronized; missing BTC is unknown.",
            "Warnings are observations only; no fills, orders, PnL or execution claims are modeled.",
            "ALGO is excluded from independent-validation rows and is not evidence of an actual alert."
        ],
        "prospectiveValidation": {
            "status": ("no_post_rule_publication_snapshots" if not prospective else
                       "awaiting_comparable_rows" if not holdout["sustainedMomentum"]["eligibleDenominator"] else
                       "awaiting_mature_outcomes" if not holdout["sustainedMomentum"]["matureOutcomes"] else
                       "post_rule_offline_outcomes_available"),
            "arms": holdout,
            "rulePublishedAt": rule_published_at,
            "publicationCount": len(prospective),
            "firstCommit": prospective[0][0] if prospective else None,
            "lastCommit": prospective[-1][0] if prospective else None,
            "warning": "Prospective validation starts only with publications strictly after rule publication."
        },
        "coverage": {
            **dict(counts),
            "btcEvidenceUnavailablePublications": counts["publications"] - counts["btcEvidencePublications"],
            "rankUnknownPublications": counts["rankAmbiguousPublications"],
            "fixedPolicyExclusions": sorted(frozen.EXCLUDED_IDS),
            "developmentExclusions": sorted(DEVELOPMENT_EXCLUSIONS),
            "exclusionsByReason": dict(sorted(exclusions.items())),
            "publicationCoverage": publication_coverage
        },
        "arms": arm_results,
        "unpairedFrozenDiagnostic": _unpaired_frozen_diagnostic(frozen_result),
        "rows": rows_out,
        "noQualifyingRows": not bool(counts["pairedEligibleRows"]),
        "noQualifyingWarnings": not any(
            result["metrics"].get("warnings", 0) for result in arm_results.values())
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--limit", type=int, default=153)
    parser.add_argument("--summary", action="store_true", help="Omit per-row arrays from output")
    args = parser.parse_args()
    result = study(lambda: frozen.archive(args.repo, args.revision, args.limit))
    result.update(
        archiveRevision=args.revision,
        publicationLimit=args.limit,
        limitReached=result["window"]["publicationCount"] == args.limit,
        shallowRepository=frozen.subprocess.check_output(
            ["git", "-C", args.repo, "rev-parse", "--is-shallow-repository"],
            env={**frozen.os.environ, "GIT_ALLOW_PROTOCOL": "",
                 "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"}
        ).decode().strip() == "true")
    if args.summary:
        del result["rows"]
        del result["coverage"]["publicationCoverage"]
        for arm in result["arms"].values():
            del arm["decisions"]
        del result["unpairedFrozenDiagnostic"]["rows"]
        del result["unpairedFrozenDiagnostic"]["warningRows"]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
