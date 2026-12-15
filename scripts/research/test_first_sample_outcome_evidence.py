"""Regression cases for point-in-time evaluation of a sampled hour."""
import unittest

from test_first_sample_outcomes import publication
import first_sample_outcomes as outcomes

STEP = outcomes.STEP


def assess(publications, cutoff=None):
    origin = publication(0)
    row = {"publicationAtMs": origin[1], "referenceClose": 100.0,
           "referenceCandleEndMs": origin[3]["publicationSlotMs"],
           "id": "xyz", "route": {"exchange": "okx", "symbol": "XYZ-USDT"}}
    outcomes._outcome(row, [origin, *publications], publications[-1][1] if cutoff is None else cutoff)
    return row


def refresh(index, hit=2, base=100.0, exchange="okx"):
    """Genuine same-ID cache refresh linked to this report's current candle."""
    route = (exchange, "XYZ-USDT" if exchange == "okx" else "XYZUSDT")
    item = publication(index, route=route)
    report, state = item[3:]
    obs = state["observations"]
    obs.update(pilotAttemptId="xyz", pilotAttemptSlotMs=report["publicationSlotMs"])
    current = report["assets"][0]["intervals"]["fiveMinute"]
    first = publication(0)[3]["publicationSlotMs"]
    obs["series"]["xyz"]["bars"] = [
        [first + (n-1)*STEP, 100.0, (110.0 if n == hit else base) if n < index else current["closeQuote"], 25.0]
        for n in range(1, index+1)]
    return item


class OutcomeEvidenceTest(unittest.TestCase):
    def test_strict_hit_requires_maturity_and_twelve_direct_closes(self):
        publications = [publication(n, close=110.0 if n == 1 else 100.0) for n in range(1, 13)]
        hour = publication(0)[1] + outcomes.HOUR
        self.assertEqual(assess(publications, cutoff=hour - 1)["outcomeStatus"], "immature")
        partial = assess(publications[:1], cutoff=hour)
        self.assertEqual(partial["outcomeStatus"], "incomplete")
        self.assertIsNone(partial["hitAtMs"])
        result = assess(publications, cutoff=hour)
        self.assertEqual(result["outcomeStatus"], "hit")
        self.assertEqual(result["hitEvidenceCommit"], publications[0][0])
        self.assertEqual(result["outcomeEvidenceCommit"], publications[-1][0])
        self.assertEqual(result["outcomeAvailableAtMs"], publications[-1][1])

    def test_delayed_complete_first_receipt_and_later_disagreement(self):
        first, later = refresh(14), refresh(15)
        result = assess([first, later])
        self.assertEqual(result["outcomeStatus"], "incomplete")
        delayed = result["delayedResearchEvidence"]
        self.assertEqual(delayed["status"], "hit")
        self.assertEqual(delayed["firstCompleteEvidence"]["commit"], first[0])
        later[4]["observations"]["series"]["xyz"]["bars"][1][2] = 100.0
        self.assertEqual(assess([first, later])["delayedResearchEvidence"]["status"], "conflicted")
        self.assertEqual(assess([first, later], cutoff=first[1])["delayedResearchEvidence"]["status"], "hit")

    def test_cache_on_another_route_or_without_matching_latest_candle_is_ineligible(self):
        wrong = refresh(13, exchange="binance")
        self.assertEqual(assess([wrong])["delayedResearchEvidence"]["status"], "incomplete")
        malformed = refresh(14)
        malformed[4]["observations"]["series"]["xyz"]["bars"][-1][2] = 99
        self.assertIsNone(assess([malformed])["delayedResearchEvidence"]["firstCompleteEvidence"])
        empty = refresh(14)
        empty[4]["observations"]["series"]["xyz"]["bars"][1][3] = 0
        self.assertIsNone(assess([empty])["delayedResearchEvidence"]["firstCompleteEvidence"])
        other = refresh(15)
        other[4]["observations"]["pilotAttemptId"] = "different"
        self.assertIsNone(assess([other])["delayedResearchEvidence"]["firstCompleteEvidence"])

    def test_cumulative_partial_caches_pin_first_complete_evidence(self):
        early, late = refresh(6), refresh(14)
        rows = late[4]["observations"]["series"]["xyz"]["bars"]
        del rows[:6]
        result = assess([early, late])
        delayed = result["delayedResearchEvidence"]
        self.assertEqual(delayed["status"], "hit")
        self.assertEqual(delayed["firstCompleteEvidence"]["commit"], late[0])
        self.assertEqual(delayed["firstCompleteEvidence"]["coverageSource"], "cumulative_caches")

    def test_baseline_contradictions_apply_only_to_the_source_with_the_discrepancy(self):
        origin_end = publication(0)[3]["publicationSlotMs"]
        cached = refresh(14)
        cached[4]["observations"]["series"]["xyz"]["bars"].insert(0, [origin_end - STEP, 100, 99, 25])
        direct = [publication(n) for n in range(1, 13)]
        direct[1] = publication(2, close=110)
        result = assess(direct + [cached])
        self.assertEqual(result["outcomeStatus"], "hit")
        self.assertIn(origin_end, result["delayedResearchEvidence"]["conflictingCloses"])
        replacement = publication(0, close=99)
        replacement = (replacement[0], replacement[1] + 1000, *replacement[2:])
        direct_only = [(*item[:4], {}) for item in [replacement] + direct]
        result = assess(direct_only + [refresh(14)])
        self.assertEqual(result["delayedResearchEvidence"]["status"], "hit")
        self.assertEqual(result["outcomeStatus"], "conflicted")
        self.assertIn(origin_end, result["directCoverage"]["conflictingCloses"])

    def test_direct_and_delayed_disagreement_does_not_replace_direct_result(self):
        direct = [publication(n) for n in range(1, 13)]
        result = assess(direct + [refresh(14)])
        self.assertEqual(result["outcomeStatus"], "miss")
        self.assertEqual(result["delayedResearchEvidence"]["status"], "conflicted")
        self.assertIsNone(result["delayedResearchEvidence"]["outcomeAvailableAtMs"])


if __name__ == "__main__":
    unittest.main()
