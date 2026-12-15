import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_sample_retrospective as retrospective

BASE = 1_800_000_000_000
STEP = retrospective.STEP


def record(index, band="101-500", strict="incomplete", delayed="incomplete"):
    start = BASE + index * 3_600_000
    symbol = "XYZ-USDT" if band == "101-500" else "ABC-USDT"
    return {
        "kind": "confirmed_warning" if index % 2 else "no_match_control",
        "id": f"asset-{index}", "rank": 300 if band == "101-500" else 700,
        "rankBand": band, "route": {"exchange": "okx", "symbol": symbol},
        "publicationAtMs": start, "outcomeWindowEndsAtMs": start + 3_600_000,
        "outcomeEvaluationCutoffAtMs": 9_000_000_000_000,
        "outcomeWindow": {"expectedStrictFiveMinuteCloses": 12},
        "outcomeStatus": strict, "directCoverage": {"conflictingCloses": []},
        "delayedResearchEvidence": {"status": delayed, "conflictingCloses": []},
        "referenceCandleEndMs": start, "referenceClose": 100.0, "referenceOpen": 100, "referenceVolume": 25,
    }


def report(records):
    return {"protocol": "first-sample-outcomes-v1", "outcomeCutoffMs": 9_000_000_000_000,
            "assessments": records}


def capture(data, status=200, endpoint="/public/instruments", params=None):
    params = params or {"instType": "SPOT", "instId": "XYZ-USDT"}
    url = retrospective.HOST + endpoint + "?" + retrospective.urlencode(params)
    return {"request": {"url": url, "method": "GET", "params": params},
            "httpStatus": status, "rawBody": json.dumps(data),
            "requestStartedAtMs": 9_000_000_000_000 + (2 if "candles" in endpoint else 0),
            "fetchedAtMs": 9_000_000_000_001 + (2 if "candles" in endpoint else 0)}


def instrument_response(symbol="XYZ-USDT", base="XYZ", quote="USDT"):
    return capture({"code": "0", "data": [{"instType": "SPOT", "instId": symbol,
                                           "baseCcy": base, "quoteCcy": quote, "state": "live"}]})


def candle_response(item, *, omit=(), duplicate=None, confirmed="1", hit=False, volume="25"):
    bars = []
    for close_at in retrospective._expected_closes(item):
        if close_at in omit:
            continue
        close = "111" if hit and close_at == retrospective._expected_closes(item)[0] else "100"
        row = [str(close_at - STEP), "100", "112", "99", close, "1", "1", volume, confirmed]
        bars.append(row)
        if duplicate == close_at:
            bars.append([*row[:4], "113", *row[5:]])
    bars.append([str(item["referenceCandleEndMs"] - STEP), "100", "100", "100", "100", "1", "1", "25", "1"])
    return capture({"code": "0", "data": bars}, endpoint="/market/history-candles",
                   params=retrospective._candle_params(item))


class FirstSampleRetrospectiveTest(unittest.TestCase):
    def test_selects_bounded_due_unresolved_windows_fairly_by_rank_band(self):
        rows = [record(i, "101-500" if i < 5 else "501-1000") for i in range(10)]
        rows.extend([record(11, strict="hit"), record(12, delayed="conflicted")])
        selected = retrospective.select(report(rows))
        self.assertEqual(selected["eligibleDueWindows"], 10)
        self.assertEqual(selected["selectedWindows"], retrospective.MAX_WINDOWS)
        self.assertEqual([row["rankBand"] for row in selected["windows"]],
                         ["101-500", "501-1000"] * 3)

    def test_complete_confirmed_public_response_is_a_separately_labelled_hit(self):
        item = record(1)
        result = retrospective.evaluate(item, instrument_response(),
                                        candle_response(item, hit=True), [], [], 9_000_000_000_000)
        self.assertEqual(result["status"], "retrospective_hit")
        self.assertEqual(result["label"], retrospective.LABEL)
        self.assertEqual(result["observedCloses"], 12)
        self.assertEqual(result["expectedCloseTimesMs"], retrospective._expected_closes(item))
        self.assertFalse(result.get("prospectivePerformance"))

    def test_zero_quote_volume_is_not_misclassified_as_a_conflict(self):
        item = record(1)
        result = retrospective.evaluate(item, instrument_response(),
                                        candle_response(item, volume="0"), [], [],
                                        9_000_000_000_000)
        self.assertEqual((result["status"], result["reason"]), ("unknown", "nonpositive_quote_volume"))

    def test_missing_unconfirmed_or_rate_limited_data_stays_unknown(self):
        item = record(2)
        cutoff = 9_000_000_000_000
        missing = retrospective.evaluate(
            item, instrument_response(), candle_response(item, omit={retrospective._expected_closes(item)[0]}),
            [], [], cutoff)
        self.assertEqual((missing["status"], missing["reason"]), ("unknown", "missing_candles"))
        unconfirmed = retrospective.evaluate(
            item, instrument_response(), candle_response(item, confirmed="0"), [], [], cutoff)
        self.assertEqual(unconfirmed["reason"], "unconfirmed_candles")
        limited = retrospective.evaluate(item, instrument_response(),
                                         capture({"code": "50011", "data": []}, status=429,
                                                 endpoint="/market/history-candles",
                                                 params=retrospective._candle_params(item)), [], [], cutoff)
        self.assertEqual((limited["status"], limited["reason"]), ("unknown", "provider_rate_limited"))

    def test_market_mismatch_and_conflicting_duplicate_or_prior_evidence_are_rejected(self):
        item = record(3)
        cutoff = 9_000_000_000_000
        mismatched = retrospective.evaluate(
            item, instrument_response("OTHER-USDT", "OTHER"), candle_response(item), [], [], cutoff)
        self.assertEqual(mismatched["reason"], "market_identity_unverified")
        duplicate = retrospective.evaluate(
            item, instrument_response(), candle_response(
                item, duplicate=retrospective._expected_closes(item)[0]), [], [], cutoff)
        self.assertEqual(duplicate["status"], "conflicted")
        repeated = candle_response(item)
        first = retrospective._expected_closes(item)[0]
        rows = json.loads(repeated["rawBody"])["data"]
        rows.append(rows[0])
        repeated["rawBody"] = json.dumps({"code": "0", "data": rows})
        self.assertEqual(retrospective.evaluate(
            item, instrument_response(), repeated, [], [], cutoff)["status"], "conflicted")
        prior = [{"closeAtMs": retrospective._expected_closes(item)[0],
                  "open": "100", "close": "99", "quoteVolume": "25"}]
        conflict = retrospective.evaluate(item, instrument_response(), candle_response(item), prior, [],
                                          cutoff)
        self.assertEqual(conflict["status"], "conflicted")

    def test_baseline_and_capture_chronology(self):
        item = record(3)
        cutoff = item["outcomeEvaluationCutoffAtMs"]
        instrument, candles = instrument_response(), candle_response(item)
        rows = json.loads(candles["rawBody"])["data"]
        baseline = rows.pop()
        candles["rawBody"] = json.dumps({"code": "0", "data": rows})
        def evaluate():
            return retrospective.evaluate(item, instrument, candles, [], [], cutoff)
        self.assertEqual(evaluate()["reason"], "unverified_reference_candle")
        baseline[7] = "26"
        rows.append(baseline)
        candles["rawBody"] = json.dumps({"code": "0", "data": rows})
        self.assertEqual(evaluate()["conflictingCloses"], [item["referenceCandleEndMs"]])
        candles["retainedBodySha256"] = "0" * 64
        self.assertEqual(evaluate()["reason"], "invalid_response_provenance")
        candles["requestStartedAtMs"] = cutoff
        self.assertEqual(evaluate()["reason"], "invalid_response_fetch_chronology")

    def test_offline_replay_reproduces_captured_result_without_network(self):
        item = record(4)
        cutoff = 9_000_000_000_000
        instrument, candles = instrument_response(), candle_response(item, hit=True)
        expected = retrospective.evaluate(item, instrument, candles, [], [], cutoff)
        bundle = {"protocol": retrospective.PROTOCOL,
                  "sourceReport": {"outcomeCutoffMs": cutoff},
                  "records": [{"source": item, "knownEvidence": [], "knownEvidenceConflicts": [],
                               "evidence": {"instrument": instrument, "candles": candles},
                               "result": expected}]}
        replayed = retrospective.replay(bundle)
        self.assertEqual(replayed["records"][0]["result"], expected)
        bundle["records"][0]["result"]["status"] = "retrospective_miss"
        with self.assertRaisesRegex(ValueError, "does not match"):
            retrospective.replay(bundle)


if __name__ == "__main__":
    unittest.main()
