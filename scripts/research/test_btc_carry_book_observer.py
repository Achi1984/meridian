import copy
import contextlib
import io
import subprocess
import unittest
from unittest.mock import patch

import btc_carry_book_observer as obs
import btc_funding_carry as carry
import publish_btc_carry_books as publisher
from test_btc_funding_carry import instruments

SLOT = carry.START + carry.HOUR


def book(symbol, stamp=SLOT + 1000, observed=SLOT + 1200, bid="100", ask="101", size="5"):
    return {"instrument": symbol, "observedAt": observed,
            "raw": {"ts": str(stamp), "bids": [[bid, size, "0", "1"]],
                    "asks": [[ask, size, "0", "1"]]}}


def pair():
    return (book(obs.SPOT, size="0.03"), book(obs.SWAP, size="2"),
            {"valid": True, "checkedAt": SLOT + 1200})


def ref(action="entry", qty=.025):
    return {"slot": SLOT, "action": action, "quantityBtc": qty,
            "spotInstrument": obs.SPOT, "swapInstrument": obs.SWAP,
            "spotOpen": 100, "swapOpen": 101}


def journal():
    result = obs.new_journal(SLOT - 120_001, start=SLOT)
    result["armedAt"] = SLOT - 100_000
    return result


class ObserverTest(unittest.TestCase):
    def test_first_scheduled_decision_is_independent_of_runner_arrival(self):
        slot = obs.FIRST_EXPECTED_SLOT
        self.assertEqual(slot, 1_796_173_200_000)
        for lead, should_collect in [(120_001, True), (120_000, True), (119_999, False), (0, False)]:
            with self.subTest(lead=lead):
                state = obs.new_journal(slot - lead)
                self.assertEqual(state["start"], slot)
                state["armedAt"] = state["createdAt"] + 1
                with patch.object(obs, "capture", return_value={"slot": slot, "status": "eligible"}):
                    calls = []
                    obs.advance(state, slot + 2, lambda: calls.append(slot))
                self.assertEqual(calls, [slot] if should_collect else [])
                self.assertEqual(state["slots"][0]["status"], "eligible" if should_collect else "missed")

    def test_late_initialization_and_restart_preserve_all_due_slots(self):
        slot = obs.FIRST_EXPECTED_SLOT
        now = slot + carry.PERIOD + carry.HOUR
        state = obs.new_journal(now)
        state["armedAt"] = now
        def no_backfill():
            self.fail("no past quote may be fetched")
        obs.advance(state, now, no_backfill)
        restored = copy.deepcopy(state)
        obs.advance(restored, now + 1, no_backfill)
        self.assertEqual(restored, state)
        self.assertEqual([r["slot"] for r in state["slots"]], [slot, slot + carry.PERIOD])
        counts = obs.report(restored, {})["counts"]
        self.assertEqual((counts["expectedDecisions"], counts["missedSlots"]), (2, 2))

    def test_restore_keeps_existing_journal_start(self):
        slot = obs.FIRST_EXPECTED_SLOT + carry.PERIOD
        existing = obs.new_journal(slot - 300_000, start=slot)
        existing.update(armedAt=slot - 200_000, references={})
        data = publisher.encode(existing)
        source = {publisher.JOURNAL: {"blob": publisher.git_blob(data)}}
        with patch.object(publisher, "snapshot", return_value=("head", source)), \
                patch.object(publisher, "blob", return_value=data):
            _, _, restored = publisher.restore("owner/repo")
        self.assertEqual(restored, existing)

    def test_sides_contracts_and_partial_depth(self):
        record = obs.capture(SLOT, pair())
        self.assertEqual(record["status"], "eligible")
        self.assertEqual(record["spot"]["freshnessMs"], 200)
        self.assertEqual(record["exchangeSkewMs"], 0)
        self.assertEqual(record["receiptSkewMs"], 0)
        self.assertEqual(record["swap"]["bids"]["venueQuantity"], 2)
        self.assertEqual(record["swap"]["bids"]["quantityBtc"], .02)
        entry = obs.compare(record, ref())
        self.assertEqual((entry["spotSide"], entry["swapSide"]), ("asks", "bids"))
        self.assertEqual((entry["spotDifferencePerBtc"], entry["swapDifferencePerBtc"]), (1, 1))
        self.assertEqual((entry["coveredBtc"], entry["fullCoverage"]), (.02, False))
        self.assertAlmostEqual(entry["coveredPairDifferenceUsdt"], .04)
        exit_result = obs.compare(record, ref("exit", .01))
        self.assertEqual((exit_result["spotSide"], exit_result["swapSide"]), ("bids", "asks"))
        self.assertEqual(exit_result["pairDifferencePerBtc"], 0)
        self.assertTrue(exit_result["fullCoverage"])

    def test_lot_rounded_depth_and_coverage_counts(self):
        cases = [
            ("0.00000001", 0.0, .025, None, (0, 0, 1, 1)),
            ("0.0000999999999999999999", 0.0, .025, None, (0, 0, 1, 1)),
            ("0.02009999", .0200, .005, .04, (0, 1, 0, 1)),
            ("0.02504999", .025, 0.0, .05, (1, 0, 0, 0)),
        ]
        for depth, covered, unresolved, difference, expected_counts in cases:
            with self.subTest(depth=depth):
                books = (book(obs.SPOT, size=depth), book(obs.SWAP, size="3"),
                         {"valid": True, "checkedAt": SLOT + 1200})
                record = obs.capture(SLOT, books)
                state = journal()
                state["slots"].append(record)
                result = obs.report(state, {SLOT: ref()})
                comparison = result["slots"][0]["comparison"]
                self.assertEqual(comparison["spotDepthBtc"], float(depth))
                self.assertEqual(comparison["spotDepthBtcExact"], depth)
                self.assertEqual(comparison["swapDepthBtc"], .03)
                self.assertEqual(comparison["coveredBtc"], covered)
                self.assertEqual(comparison["unresolvedBtc"], unresolved)
                if difference is None:
                    self.assertIsNone(comparison["coveredPairDifferenceUsdt"])
                else:
                    self.assertAlmostEqual(comparison["coveredPairDifferenceUsdt"], difference)
                counts = result["counts"]
                self.assertEqual((counts["matchedActions"], counts["partialCoverage"],
                                  counts["zeroUsableDepth"], counts["unresolvedDecisions"]),
                                 expected_counts)

    def test_swap_depth_is_not_rounded_up_to_a_lot(self):
        contracts = "0.0099999999999999999999999999999999"
        books = (book(obs.SPOT, size=".03"), book(obs.SWAP, size=contracts),
                 {"valid": True, "checkedAt": SLOT + 1200})
        comparison = obs.compare(obs.capture(SLOT, books), ref())
        self.assertEqual(comparison["swapDepthBtcExact"], "0.000099999999999999999999999999999999")
        self.assertEqual(comparison["coveredBtc"], 0)
        self.assertEqual(comparison["unresolvedBtc"], .025)

    def test_invalid_pairs(self):
        cases = []
        p = list(pair()); p[0]["raw"]["ts"] = str(SLOT - 1); cases.append(p)
        p = list(pair()); p[0]["observedAt"] = SLOT + 6001; cases.append(p)
        p = list(pair()); p[0]["observedAt"] = SLOT + obs.CONFIG["windowMs"] + 1; cases.append(p)
        p = list(pair()); p[0] = {"instrument": obs.SPOT, "error": "timeout"}; cases.append(p)
        p = list(pair()); p[0]["raw"]["asks"][0][0] = "99"; cases.append(p)
        p = list(pair()); p[1]["raw"]["ts"] = str(SLOT + 4000); p[1]["observedAt"] = SLOT + 4000; cases.append(p)
        p = list(pair()); p[1]["instrument"] = obs.SPOT; cases.append(p)
        p = list(pair()); p[2]["valid"] = False; cases.append(p)
        p = list(pair()); p[0]["raw"]["bids"][0][0] = "1e1000"; cases.append(p)
        p = list(pair()); p[0]["raw"]["bids"][0][1] = "1e-1000"; cases.append(p)
        for value in cases:
            with self.subTest(value=value):
                self.assertEqual(obs.capture(SLOT, value)["status"], "unresolved")

    def test_restart_missed_no_backdating_and_zero_activity(self):
        state = journal()
        self.assertEqual(state["start"], SLOT)
        self.assertEqual(obs.report(state, {})["counts"]["expectedDecisions"], 0)
        obs.advance(state, SLOT + obs.CONFIG["windowMs"] + 1,
                    lambda: self.fail("late observations forbidden"))
        self.assertEqual(state["slots"][0]["status"], "missed")
        restored = copy.deepcopy(state)
        def next_pair():
            return (book(obs.SPOT, stamp=SLOT + carry.PERIOD + 500, observed=SLOT + carry.PERIOD + 700),
                    book(obs.SWAP, stamp=SLOT + carry.PERIOD + 500, observed=SLOT + carry.PERIOD + 700),
                    {"valid": True, "checkedAt": SLOT + carry.PERIOD + 700})
        obs.advance(restored, SLOT + carry.PERIOD + 1000, next_pair)
        obs.advance(restored, SLOT + carry.PERIOD + 2000, lambda: self.fail("duplicate"))
        self.assertEqual(len(restored["slots"]), 2)
        self.assertEqual(restored["slots"][1]["status"], "eligible")
        report = obs.report(restored, {SLOT: ref("idle", 0)})
        self.assertEqual(report["counts"]["idleDecisions"], 1)
        self.assertEqual(report["counts"]["unresolvedReferences"], 1)
        self.assertEqual(report["counts"]["missedSlots"], 1)

    def test_multiple_skipped_slots_and_inclusive_end(self):
        final = carry.END + carry.HOUR
        state = obs.new_journal(final - 2 * carry.PERIOD - 120_001, start=final - 2 * carry.PERIOD)
        state["armedAt"] = state["createdAt"] + 1
        obs.advance(state, final + obs.CONFIG["windowMs"] + 1,
                    lambda: self.fail("missed slot must not be sampled"))
        self.assertEqual([x["slot"] for x in state["slots"]],
                         [final - 2 * carry.PERIOD, final - carry.PERIOD, final])
        self.assertTrue(all(x["status"] == "missed" for x in state["slots"]))
        obs.advance(state, final + 3 * carry.PERIOD, lambda: self.fail("past end"))
        self.assertEqual(len(state["slots"]), 3)

    def test_exact_matching(self):
        record = obs.capture(SLOT, pair())
        for key, value in (("slot", SLOT + carry.PERIOD), ("spotInstrument", "ETH-USDT"),
                           ("swapInstrument", "BTC-USD-SWAP"), ("quantityBtc", 0),
                           ("quantityBtc", .02501), ("action", "hold")):
            reference = ref()
            reference[key] = value
            with self.assertRaises(ValueError):
                obs.compare(record, reference)
        state = journal()
        state["slots"].append(record)
        counts = obs.report(state, {SLOT: ref()})["counts"]
        self.assertEqual((counts["expectedDecisions"], counts["validPairs"], counts["eligibleActions"],
                          counts["matchedActions"], counts["partialCoverage"]), (1, 1, 1, 0, 1))

    def test_references_equal_frozen_replay_transitions(self):
        def read(path, after=None, **kwargs):
            if path == "public/instruments":
                return instruments(kwargs["instType"])
            if path.startswith("public/"):
                latest = (after - 1) // carry.PERIOD * carry.PERIOD
                return [dict(fundingTime=latest-i*carry.PERIOD, realizedRate=".001") for i in range(100)]
            latest = (after - 1) // carry.HOUR * carry.HOUR
            return [[latest-i*carry.HOUR, "100", "1"] for i in range(100)]
        self.assertEqual(obs.references(SLOT, read), {})
        references = obs.references(carry.START + 2 * carry.HOUR, read)
        account = carry.forward(carry.START + 2 * carry.HOUR, read)["accounts"]["filtered"]
        self.assertEqual(references[SLOT]["action"], "entry")
        self.assertEqual(references[SLOT]["quantityBtc"], account["quantity"])
        self.assertEqual(references[SLOT]["spotOpen"], 100)

    def test_frozen_account_fixture_is_identical(self):
        def read(path, after=None, **kwargs):
            if path == "public/instruments":
                return instruments(kwargs["instType"])
            if path.startswith("public/"):
                latest = (after - 1) // carry.PERIOD * carry.PERIOD
                return [dict(fundingTime=latest-i*carry.PERIOD, realizedRate="0.00001") for i in range(100)]
            latest = (after - 1) // carry.HOUR * carry.HOUR
            return [[latest-i*carry.HOUR, "100", "1"] for i in range(100)]
        expected = {
            "fundingDiagnostics": {
                "firstSettlement": 1795392000000, "lastSettlement": carry.START,
                "count": 21, "meanRate": 1e-05, "medianRate": 1e-05,
                "positiveCount": 21, "positiveShare": 1.0,
                "largestPositiveShareOfPositiveRates": 0.04761904761904762, "meanRateExcludingHighest": 1e-05,
            },
            "asOf": 1795975200000, "start": 1795968000000, "lastObservation": 1795968000000,
            "btcLot": .0001, "phase": "running", "accounts": {
                "always": {"basis": 0.0, "cashBenchmark": 1000.0, "costs": 0.8400000000000001,
                           "decisionAt": 1795971600000, "drawdown": 0.0016800000000000148,
                           "entries": 1, "equity": 998.3199999999999, "exitReserve": 0.8400000000000001,
                           "exits": 0, "funding": 0.0, "holdBenchmark": 997.4033756117047,
                           "meanRate": 1e-05, "observations": 1, "pnl": -1.6800000000000637,
                           "quantity": 4.0, "settlementsHeld": 0},
                "filtered": {"basis": 0.0, "cashBenchmark": 1000.0, "costs": 0.0,
                             "decisionAt": 1795971600000, "drawdown": 0.0, "entries": 0,
                             "equity": 1000.0, "exitReserve": 0.0, "exits": 0, "funding": 0.0,
                             "holdBenchmark": 997.4033756117047, "meanRate": 1e-05,
                             "observations": 1, "pnl": 0.0, "quantity": 0.0, "settlementsHeld": 0}}}
        self.assertEqual(carry.forward(carry.START + 2 * carry.HOUR, read), expected)

    def test_metadata_change_is_captured(self):
        def metadata(path, instType, **kwargs):
            rows = instruments(instType)
            if instType == "SWAP":
                rows[0]["ctVal"] = "0.1"
            return rows
        result = obs.read_pair(lambda symbol: book(symbol)["raw"], lambda: SLOT + 1200, metadata)
        self.assertFalse(result[2]["valid"])
        self.assertEqual(obs.capture(SLOT, result)["status"], "unresolved")

    def test_publish_refuses_lost_or_changed_journal(self):
        state = journal()
        state["references"] = {}
        source = {publisher.JOURNAL: {"blob": "prior", "revision": "a"},
                  publisher.REPORT: {"blob": "prior-report", "revision": "a"}}
        changed = copy.deepcopy(source)
        changed[publisher.JOURNAL]["revision"] = "b"
        with patch.object(publisher, "snapshot", return_value=("head", changed)):
            with self.assertRaisesRegex(ValueError, "changed"):
                publisher.publish("owner/repo", "head", source, state)
        tree = {"truncated": False, "tree": []}
        with patch.object(publisher, "api", side_effect=[{"object": {"sha": "h"}}, {"tree": {"sha": "t"}},
                                                        tree, [{"sha": "old"}]]):
            with self.assertRaisesRegex(ValueError, "history lost"):
                publisher.snapshot("owner/repo")

    def test_publication_crosses_slot_and_rechecks(self):
        state = journal()
        state["references"] = {}
        advance = obs.advance
        fetches = []
        def fetch_pair():
            fetches.append(True)
            return pair()
        with patch.object(publisher, "restore", return_value=("h", {}, state)), \
                patch.object(publisher, "publish", return_value=("h", {})), \
                patch.object(publisher, "now_ms", side_effect=[SLOT - 1000, SLOT - 1, SLOT + 100,
                                                               SLOT + 101, SLOT + 102]), \
                patch.object(obs, "advance", side_effect=lambda state, now: advance(state, now, fetch_pair)) as advances, \
                patch.object(obs, "references", side_effect=ValueError("not ready")), \
                contextlib.redirect_stdout(io.StringIO()):
            publisher.run("owner/repo")
        self.assertEqual(len(state["slots"]), 1)
        self.assertEqual(state["slots"][0]["status"], "eligible")
        self.assertEqual([call.args[1] for call in advances.call_args_list], [SLOT - 1, SLOT + 101])
        self.assertEqual(len(fetches), 1)

    def test_initial_publication_crosses_start(self):
        state = obs.new_journal(SLOT - 120_001, start=SLOT)
        state["armedAt"] = SLOT + 1
        obs.advance(state, SLOT + 1000, lambda: self.fail("cannot collect before declaration"))
        self.assertEqual(state["slots"][0]["status"], "missed")
        self.assertEqual(state["slots"][0]["reason"], "cohort not armed before slot")

    def test_unrelated_branch_updates_retry(self):
        state = journal()
        state["references"] = {}
        source = {publisher.JOURNAL: {"blob": "a", "revision": "r"},
                  publisher.REPORT: {"blob": "b", "revision": "r"}}
        target = {
            publisher.JOURNAL: {"blob": publisher.git_blob(publisher.encode(state)), "revision": "new"},
            publisher.REPORT: {"blob": publisher.git_blob(publisher.encode(obs.report(state, {}))), "revision": "new"},
        }
        with patch.object(publisher, "snapshot", side_effect=[("h1", source), ("h2", source), ("h3", target)]), \
                patch.object(publisher, "commit_files", side_effect=[subprocess.CalledProcessError(1, "gh"), "h3"]) as commit:
            head, result = publisher.publish("owner/repo", "h0", source, state)
        self.assertEqual((head, result), ("h3", target))
        self.assertEqual([call.args[1] for call in commit.call_args_list], ["h1", "h2"])


if __name__ == "__main__":
    unittest.main()
