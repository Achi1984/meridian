"""Bounded public-candle follow-up for unresolved first-sample windows."""
import argparse
import base64
import hashlib
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from pathlib import Path

import first_sample_outcomes as outcomes

PROTOCOL = "first-sample-retrospective-v1"
LABEL = "retrospective_public_candle_research_only"
MAX_WINDOWS = 6
MAX_RESPONSE_BYTES = 256 * 1024
REQUEST_TIMEOUT_SECONDS = 10
STEP = 300_000
HOUR = 12 * STEP
HOST = "https://eea.okx.com/api/v5"
SHA = re.compile(r"[0-9a-f]{40}\Z")
INSTRUMENT = re.compile(r"[A-Z0-9]{1,24}-USDT\Z")
IDENTIFIER = re.compile(r"[a-z0-9-]{1,200}\Z")
BASE_SYMBOL = re.compile(r"[A-Z0-9]{1,24}\Z")


def _decimal(value, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return result if result.is_finite() and (
        result > 0 or allow_zero and result == 0) else None


def _iso_ms(value):
    return datetime.fromtimestamp(value / 1000, timezone.utc).isoformat().replace("+00:00", "Z")


def _expected_closes(record):
    start = record["publicationAtMs"]
    horizon = start + HOUR
    return list(range((start // STEP + 1) * STEP, horizon + 1, STEP))


def _eligible(report, record):
    if (not isinstance(record, dict) or record.get("kind") not in
            ("confirmed_warning", "no_match_control")
            or record.get("outcomeStatus") != "incomplete"):
        return False
    delayed = record.get("delayedResearchEvidence")
    if not isinstance(delayed, dict) or delayed.get("status") != "incomplete":
        return False
    try:
        origin = record["publicationAtMs"]
        cutoff = report["outcomeCutoffMs"]
        horizon = record["outcomeWindowEndsAtMs"]
        expected = _expected_closes(record)
        route = record["route"]
        symbol = route["symbol"]
        reference = record["referenceClose"]
        window = record["outcomeWindow"]
    except (KeyError, TypeError, ValueError, OverflowError):
        return False
    return (type(origin) is int and type(cutoff) is int and type(horizon) is int
            and horizon == origin + HOUR and horizon <= cutoff
            and record.get("outcomeEvaluationCutoffAtMs") == cutoff
            and len(expected) == 12 and isinstance(window, dict)
            and window.get("expectedStrictFiveMinuteCloses") == 12
            and record.get("rankBand") in ("101-500", "501-1000")
            and type(record.get("rank")) is int
            and (101 <= record["rank"] <= 500 if record["rankBand"] == "101-500"
                 else 501 <= record["rank"] <= 1000)
            and isinstance(record.get("id"), str) and IDENTIFIER.fullmatch(record["id"]) is not None
            and isinstance(route, dict)
            and route.get("exchange") == "okx" and isinstance(symbol, str)
            and INSTRUMENT.fullmatch(symbol) is not None
            and _decimal(reference) is not None
            and record.get("directCoverage", {}).get("conflictingCloses") == []
            and delayed.get("conflictingCloses") == [])


def select(report, max_windows=MAX_WINDOWS):
    if (not isinstance(report, dict) or report.get("protocol") != "first-sample-outcomes-v1"
            or type(max_windows) is not int or not 1 <= max_windows <= MAX_WINDOWS):
        raise ValueError("invalid pinned first-sample report or selection budget")
    bands = defaultdict(list)
    eligible_count = 0
    seen = set()
    for row in report.get("assessments", []):
        if not _eligible(report, row):
            continue
        key = (row["id"], row["route"]["exchange"], row["route"]["symbol"],
               row["publicationAtMs"], row["outcomeWindowEndsAtMs"])
        if key in seen:
            continue
        seen.add(key)
        eligible_count += 1
        row = dict(row)
        row["_windowKey"] = key
        bands[row["rankBand"]].append(row)
    for band in bands:
        bands[band].sort(key=lambda row: (row["publicationAtMs"], row["rank"], row["id"]))
    selected, cursors = [], {band: 0 for band in ("101-500", "501-1000")}
    next_band = "101-500"
    while len(selected) < max_windows:
        found = False
        for offset in range(2):
            band = ("101-500", "501-1000")[(("101-500", "501-1000").index(next_band) + offset) % 2]
            if cursors[band] < len(bands[band]):
                row = bands[band][cursors[band]]
                cursors[band] += 1
                selected.append(row)
                next_band = "501-1000" if band == "101-500" else "101-500"
                found = True
                break
        if not found:
            break
    for row in selected:
        row.pop("_windowKey", None)
    return {"eligibleDueWindows": eligible_count, "selectedWindows": len(selected),
            "maxWindows": max_windows, "policy": "publication_order_round_robin_rank_band",
            "windows": selected}


def known_evidence(record, publications, cutoff_ms):
    """Collect all previously captured values for expected closes on this route."""
    ident = record["id"]
    route = (record["route"]["exchange"], record["route"]["symbol"])
    expected = set(_expected_closes(record))
    checks = expected | {record["referenceCandleEndMs"]}
    values, conflicts = {}, set()
    for commit, published, _, report, state in publications:
        if not record["publicationAtMs"] < published <= cutoff_ms:
            continue
        bar = outcomes._direct_bar(report, published, ident, route)
        if bar is None:
            continue
        direct = {bar.end: (bar.open, bar.close, bar.volume)} if bar.end in checks else {}
        cached = outcomes._cached_bars(state, report, ident, bar, checks)
        for kind, source_values in (("cached", cached), ("direct", direct)):
            for end, value in source_values.items():
                if end not in expected:
                    continue
                normalized = tuple(_decimal(item, allow_zero=index == 2)
                                   for index, item in enumerate(value))
                if any(item is None for item in normalized):
                    conflicts.add(end)
                elif end in values and values[end] != normalized:
                    conflicts.add(end)
                else:
                    values[end] = normalized
                    item = values.setdefault((end, "sources"), [])
                    item.append({"commit": commit, "availableAtMs": published, "evidenceType": kind})
    return ([{"closeAtMs": end, "open": str(value[0]), "close": str(value[1]),
              "quoteVolume": str(value[2]), "sources": values.get((end, "sources"), [])}
             for end, value in sorted((key, value) for key, value in values.items()
                                      if isinstance(key, int))],
            sorted(conflicts))


class _OriginalRouteOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _response_record(endpoint, params):
    url = HOST + endpoint + "?" + urlencode(params)
    request_info = {"url": url, "method": "GET", "params": params}
    request = Request(url, headers={"User-Agent": "Meridian-Research/1",
                                    "Accept": "application/json"})
    started_ms = time.time_ns() // 1_000_000
    try:
        with build_opener(_OriginalRouteOnly()).open(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            status = response.status
            headers = {key.lower(): response.headers.get(key) for key in ("Date", "Content-Type")}
    except HTTPError as exc:
        raw = exc.read(MAX_RESPONSE_BYTES + 1)
        status = exc.code
        headers = {key.lower(): exc.headers.get(key) for key in ("Date", "Content-Type")}
    except (URLError, TimeoutError, OSError) as exc:
        return {"request": request_info, "requestStartedAtMs": started_ms,
                "fetchedAtMs": time.time_ns() // 1_000_000, "httpStatus": None,
                "responseHeaders": {}, "rawBody": "", "transportError": type(exc).__name__}
    fetched_ms = time.time_ns() // 1_000_000
    retained = raw[:MAX_RESPONSE_BYTES]
    try:
        body = {"rawBody": retained.decode("utf-8")}
    except UnicodeDecodeError:
        body = {"rawBodyBase64": base64.b64encode(retained).decode("ascii")}
    return {"request": request_info, "requestStartedAtMs": started_ms,
            "fetchedAtMs": fetched_ms, "httpStatus": status,
            "responseHeaders": headers, **body, "retainedBodySha256": hashlib.sha256(retained).hexdigest(),
            "oversize": len(raw) > MAX_RESPONSE_BYTES}


def _parse_response(capture):
    if not isinstance(capture, dict):
        return None, "invalid_response_capture"
    if (type(capture.get("requestStartedAtMs")) is not int
            or type(capture.get("fetchedAtMs")) is not int
            or capture["fetchedAtMs"] < capture["requestStartedAtMs"]
            or not isinstance(capture.get("rawBody", capture.get("rawBodyBase64")), str)):
        return None, "invalid_response_provenance"
    try:
        raw = (capture["rawBody"].encode("utf-8") if "rawBody" in capture
               else base64.b64decode(capture["rawBodyBase64"], validate=True))
    except (ValueError, UnicodeError):
        return None, "invalid_response_provenance"
    if (len(raw) > MAX_RESPONSE_BYTES or
            ("retainedBodySha256" in capture and hashlib.sha256(raw).hexdigest() != capture["retainedBodySha256"])):
        return None, "invalid_response_provenance"
    status = capture.get("httpStatus")
    if status in (418, 429):
        return None, "provider_rate_limited"
    if capture.get("transportError"):
        return None, "provider_unavailable"
    if status != 200:
        return None, "provider_http_error"
    if capture.get("oversize"):
        return None, "oversize_response"
    try:
        data = json.loads(raw.decode("utf-8"))
    except (TypeError, ValueError):
        return None, "invalid_json_response"
    if not isinstance(data, dict) or data.get("code") != "0":
        return None, "provider_error"
    rows = data.get("data")
    if not isinstance(rows, list):
        return None, "invalid_provider_data"
    return rows, None


def _request_matches(capture, endpoint, params):
    expected = {"url": HOST + endpoint + "?" + urlencode(params),
                "method": "GET", "params": params}
    return capture.get("request") == expected


def _market_identity(record, capture):
    if not isinstance(capture, dict) or capture.get("skippedReason"):
        return capture.get("skippedReason", "invalid_response_capture") if isinstance(capture, dict) else (
            "invalid_response_capture")
    symbol = record["route"]["symbol"]
    if not _request_matches(capture, "/public/instruments", {"instType": "SPOT", "instId": symbol}):
        return "request_provenance_mismatch"
    rows, error = _parse_response(capture)
    if error:
        return error
    base = symbol.removesuffix("-USDT")
    if BASE_SYMBOL.fullmatch(base) is None:
        return "market_identity_unverified"
    if (len(rows) != 1 or not isinstance(rows[0], dict)
            or rows[0].get("instType") != "SPOT" or rows[0].get("instId") != symbol
            or rows[0].get("baseCcy") != base or rows[0].get("quoteCcy") != "USDT"
            or rows[0].get("state") != "live"):
        return "market_identity_unverified"
    return None


def _candle_values(record, capture, known, known_conflicts, cutoff_ms):
    """Validate all twelve exact close times and score only the retrospective result."""
    expected = _expected_closes(record)
    baseline = record["referenceCandleEndMs"]
    params = _candle_params(record)
    if not isinstance(capture, dict) or not _request_matches(
            capture, "/market/history-candles", params):
        return {"status": "unknown", "reason": "request_provenance_mismatch",
                "observedCloses": 0, "missingCloses": expected, "conflictingCloses": []}
    rows, error = _parse_response(capture)
    if error:
        return {"status": "unknown", "reason": error, "observedCloses": 0,
                "missingCloses": expected, "conflictingCloses": []}
    if (record["outcomeWindowEndsAtMs"] > cutoff_ms or
            capture["requestStartedAtMs"] < cutoff_ms or any(close > cutoff_ms for close in expected)):
        return {"status": "unknown", "reason": "after_as_of_cutoff", "observedCloses": 0,
                "missingCloses": expected, "conflictingCloses": []}
    bars, conflicts, unconfirmed, seen = {}, set(known_conflicts), set(), set()
    for row in rows:
        if (not isinstance(row, list) or not row or not isinstance(row[0], str)
                or not row[0].isdigit()):
            continue
        start = int(row[0])
        close_at = start + STEP
        if close_at != baseline and close_at not in expected:
            continue
        if close_at in seen:
            conflicts.add(close_at)
        seen.add(close_at)
        if len(row) < 9:
            conflicts.add(close_at)
            continue
        if row[8] != "1":
            unconfirmed.add(close_at)
            continue
        values = (_decimal(row[1]), _decimal(row[4]), _decimal(row[7], allow_zero=True))
        high, low = _decimal(row[2]), _decimal(row[3])
        if (any(value is None for value in values) or high is None or low is None
                or not low <= min(values[0], values[1]) <= max(values[0], values[1]) <= high):
            conflicts.add(close_at)
            continue
        previous = bars.get(close_at)
        if previous is not None:
            conflicts.add(close_at)
        else:
            bars[close_at] = values
    known_by_close = {item["closeAtMs"]: (
        _decimal(item["open"]), _decimal(item["close"]),
        _decimal(item["quoteVolume"], allow_zero=True)) for item in known}
    for close_at, value in bars.items():
        if close_at in known_by_close and known_by_close[close_at] != value:
            conflicts.add(close_at)
    reference_values = tuple(_decimal(record[key], allow_zero=key == "referenceVolume")
                             for key in ("referenceOpen", "referenceClose", "referenceVolume"))
    if baseline in bars and bars[baseline] != reference_values:
        conflicts.add(baseline)
    missing = [end for end in expected if end not in bars or end in unconfirmed or end in conflicts]
    if conflicts:
        return {"status": "conflicted", "reason": "conflict_with_captured_evidence_or_duplicate",
                "observedCloses": len(set(expected) & (set(bars) - conflicts)), "missingCloses": missing,
                "conflictingCloses": sorted(conflicts)}
    if baseline not in bars or baseline in unconfirmed:
        return {"status": "unknown", "reason": "unverified_reference_candle",
                "observedCloses": len(set(expected) & bars.keys()), "missingCloses": missing,
                "conflictingCloses": []}
    if unconfirmed or missing:
        return {"status": "unknown",
                "reason": "unconfirmed_candles" if unconfirmed else "missing_candles",
                "observedCloses": len(set(expected) & bars.keys()), "missingCloses": missing,
                "unconfirmedCloses": sorted(unconfirmed), "conflictingCloses": []}
    zero_ends = [end for end in expected if bars[end][2] == 0]
    if zero_ends:
        return {"status": "unknown", "reason": "nonpositive_quote_volume",
                "observedCloses": 12, "missingCloses": [], "zeroVolumeCloses": zero_ends,
                "conflictingCloses": []}
    reference = _decimal(record["referenceClose"])
    if reference is None or type(record.get("referenceCandleEndMs")) is not int:
        return {"status": "unknown", "reason": "invalid_reference_close", "observedCloses": 12,
                "missingCloses": [], "conflictingCloses": []}
    hit_at = next((end for end in expected if bars[end][1] >= reference * Decimal("1.10")), None)
    return {"status": "retrospective_hit" if hit_at is not None else "retrospective_miss",
            "label": LABEL, "reason": None, "observedCloses": 12, "missingCloses": [],
            "conflictingCloses": [], "hitAtMs": hit_at, "referenceClose": str(reference),
            "referenceCandleEndMs": record["referenceCandleEndMs"],
            "windowEndsAtMs": record["outcomeWindowEndsAtMs"],
            "asOfCutoffAtMs": cutoff_ms}


def evaluate(record, instrument_capture, candles_capture, known, known_conflicts, cutoff_ms):
    expected = _expected_closes(record)
    result = {"status": "unknown", "label": LABEL, "expectedCloseTimesMs": expected,
              "referenceClose": str(record["referenceClose"]),
              "referenceCandleEndMs": record["referenceCandleEndMs"]}
    if known_conflicts:
        result.update(status="conflicted", reason="previously_captured_evidence_conflict",
                      observedCloses=0, missingCloses=expected, conflictingCloses=known_conflicts)
    elif isinstance(instrument_capture, dict) and instrument_capture.get("skippedReason"):
        result.update(reason=instrument_capture["skippedReason"], observedCloses=0,
                      missingCloses=expected, conflictingCloses=[])
    else:
        error = _market_identity(record, instrument_capture)
        if error is None and (instrument_capture["requestStartedAtMs"] < cutoff_ms
                              or (isinstance(candles_capture, dict)
                                  and type(candles_capture.get("requestStartedAtMs")) is int
                                  and candles_capture["requestStartedAtMs"] < instrument_capture["fetchedAtMs"])):
            error = "invalid_response_fetch_chronology"
        if error:
            result.update(reason=error, observedCloses=0,
                          missingCloses=expected, conflictingCloses=[])
        else:
            result = _candle_values(record, candles_capture, known, known_conflicts, cutoff_ms)
            result.update(label=LABEL, expectedCloseTimesMs=expected,
                          referenceClose=str(record["referenceClose"]),
                          referenceCandleEndMs=record["referenceCandleEndMs"])
    return result


def _market_request(record):
    return _response_record("/public/instruments", {
        "instType": "SPOT", "instId": record["route"]["symbol"]})


def _candle_params(record):
    last = _expected_closes(record)[-1]
    count = (last - record["referenceCandleEndMs"]) // STEP + 1
    if not 13 <= count <= 15:
        raise ValueError("invalid pinned reference candle window")
    return {"instId": record["route"]["symbol"], "bar": "5m",
            "after": str(last), "limit": str(count)}


def _candles_request(record):
    return _response_record("/market/history-candles", _candle_params(record))


def build(report, publications, revision, fetch=True):
    selection = select(report)
    by_commit = {item[0]: item for item in publications}
    records = []
    for source in selection["windows"]:
        origin = by_commit.get(source.get("publicationCommit"))
        verified = outcomes._origin_bar(origin) if origin else None
        known, known_conflicts = known_evidence(source, publications, report["outcomeCutoffMs"])
        reason = None
        if (verified is None or verified[0] != source.get("id")
                or verified[1] != (source["route"]["exchange"], source["route"]["symbol"])
                or verified[2].end != source.get("referenceCandleEndMs")):
            reason = "origin_evidence_not_verified"
        else:
            base = origin[2].get("assessment", {}).get("assetIdentity", {}).get("symbol")
            if (not isinstance(base, str) or source["route"]["symbol"] != base.upper() + "-USDT"
                    or BASE_SYMBOL.fullmatch(base.upper()) is None or source["route"]["exchange"] != "okx"):
                reason = "original_market_identity_mismatch"
        if known_conflicts:
            reason = "previously_captured_evidence_conflict"
        if reason is None and not fetch:
            reason = "offline_only"
        if reason:
            instrument = {"skippedReason": reason}
            candles = dict(instrument)
        else:
            instrument = _market_request(source)
            identity_error = _market_identity(source, instrument)
            candles = {"skippedReason": identity_error} if identity_error else _candles_request(source)
        records.append({
            "source": source, "knownEvidence": known,
            "knownEvidenceConflicts": known_conflicts,
            "evidence": {"instrument": instrument, "candles": candles},
            "result": evaluate(source, instrument, candles, known, known_conflicts,
                               report["outcomeCutoffMs"]),
        })
    return {
        "protocol": PROTOCOL, "label": LABEL,
        "sourceReport": {"protocol": report["protocol"], "archiveRevision": revision,
                         "outcomeCutoffMs": report["outcomeCutoffMs"]},
        "selection": {key: value for key, value in selection.items() if key != "windows"} |
                     {"selectedWindows": len(records)},
        "records": records,
        "safety": {"network": "public OKX EEA reads only" if fetch else "offline replay only",
                   "exchangeCredentialsUsed": False,
                   "githubTokenUsedForPinnedArchiveRead": fetch,
                   "maxWindows": MAX_WINDOWS, "maxPublicRequests": 2 * MAX_WINDOWS,
                   "ordersSent": 0, "accountsModified": False,
                   "scannerOrPrimaryScoreChanged": False,
                   "prospectivePerformanceOrFillEvidence": False},
    }


def replay(bundle):
    if not isinstance(bundle, dict) or bundle.get("protocol") != PROTOCOL:
        raise ValueError("not a first-sample-retrospective-v1 evidence bundle")
    cutoff = bundle.get("sourceReport", {}).get("outcomeCutoffMs")
    if type(cutoff) is not int:
        raise ValueError("missing pinned as-of cutoff")
    items = bundle.get("records")
    if not isinstance(items, list) or len(items) > MAX_WINDOWS:
        raise ValueError("invalid retrospective record count")
    records, seen = [], set()
    for item in items:
        source, evidence = item.get("source"), item.get("evidence")
        if not isinstance(source, dict) or not isinstance(evidence, dict):
            raise ValueError("invalid evidence record")
        key = (source.get("id"), source.get("publicationAtMs"))
        if key in seen or not _eligible({"outcomeCutoffMs": cutoff}, source):
            raise ValueError("invalid or duplicate pinned retrospective window")
        seen.add(key)
        result = evaluate(source, evidence.get("instrument", {}), evidence.get("candles", {}),
                          item.get("knownEvidence", []), item.get("knownEvidenceConflicts", []),
                          cutoff)
        if item.get("result") != result:
            raise ValueError("offline replay does not match the captured result")
        records.append(item)
    return {**bundle, "records": records,
            "offlineReplay": {"verified": True, "recordsReplayed": len(records),
                              "networkRequests": 0}}


def _summary(bundle):
    source = bundle["sourceReport"]
    lines = [
        "# First-sample-Retrospektivprüfung",
        "",
        "- Separat gekennzeichnete historische OKX-EEA-Forschung; kein prospektiver Warnleistungstest und kein Fill-Nachweis.",
        f"- Fixierter Daten-SHA: `{source['archiveRevision']}`",
        f"- Ursprünglicher Auswertungsstichtag (UTC): {_iso_ms(source['outcomeCutoffMs'])}",
        f"- Ausgewählte Fenster: {bundle['selection']['selectedWindows']} / höchstens "
        f"{bundle['selection']['maxWindows']}; Auswahl: {bundle['selection']['policy']}",
        "- Abrufzeitpunkt und historische Kerzenschlusszeit sind getrennte Felder in den Rohbelegen.",
        "",
        "| Rangband | ID | Kohorte | Status | Beobachtete Schlusskurse | Grund |",
        "| --- | --- | --- | --- | ---: | --- |",
    ]
    for item in bundle["records"]:
        row, result = item["source"], item["result"]
        lines.append(f"| {row['rankBand']} | {row['id']} | {row['kind']} | {result['status']} | "
                     f"{result.get('observedCloses', 0)} / 12 | {result.get('reason') or '—'} |")
    if not bundle["records"]:
        lines.append("| — | — | — | unknown | 0 / 12 | Kein gültiges, fälliges Fenster ausgewählt |")
    lines.extend(["", "Vollständige rohe Provider-Antworten, Request-Parameter, Zeitstempel und "
                  "reproduzierbare Ergebnisse befinden sich im JSON-Artefakt.", ""])
    return "\n".join(lines)


def _load_publications(repo, revision, report):
    if not SHA.fullmatch(revision) or report.get("archiveRevision") != revision:
        raise ValueError("revision must be a full lowercase 40-character data SHA")
    publications = list(outcomes.archive(repo, revision, 153))
    generated = outcomes.study(publications)
    for key, value in generated.items():
        if report.get(key) != value:
            raise ValueError(f"pinned outcome report does not match archive field {key}")
    return publications


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", help="bounded local archive from first_sample_acquire.py")
    parser.add_argument("--revision", help="full lowercase 40-character data commit SHA")
    parser.add_argument("--outcomes", help="matching first_sample_outcomes.py JSON report")
    parser.add_argument("--output", required=True, help="evidence bundle or replay JSON output")
    parser.add_argument("--summary", help="optional Markdown summary path")
    parser.add_argument("--replay", help="reproduce results from a saved raw evidence bundle offline")
    args = parser.parse_args()
    try:
        if args.replay and args.summary:
            raise ValueError("--summary is available only when creating the evidence bundle")
        if args.replay:
            result = replay(json.loads(Path(args.replay).read_text(encoding="utf-8")))
        else:
            if not (args.repo and args.revision and args.outcomes):
                raise ValueError("--repo, --revision and --outcomes are required for acquisition")
            report = json.loads(Path(args.outcomes).read_text(encoding="utf-8"))
            if not isinstance(report, dict):
                raise ValueError("outcome report must be a JSON object")
            publications = _load_publications(args.repo, args.revision, report)
            result = build(report, publications, args.revision)
        Path(args.output).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                                     encoding="utf-8")
        if args.summary:
            Path(args.summary).write_text(_summary(result), encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
