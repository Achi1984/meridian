import copy
import unittest
from unittest.mock import patch

import btc_compound_paper as model
import btc_hybrid_short_exception as study
import btc_regime_hybrid as hybrid

H = study.HOUR


def bars():
    data = {i * H: (100, 102, 98, 100) for i in range(-720, 5)}
    data[-2 * H] = (100, 105, 99, 104)
    data[-H] = (100, 101, 96, 98)
    data[0] = (100, 102, 97, 99)
    data[H] = (99, 100, 95, 97)
    data[2 * H] = (110, 111, 108, 109)
    return data


class ComparisonTest(unittest.TestCase):
    def test_exception_actually_opens_with_original_sizing_trail_and_stop(self):
        data = bars()
        self.assertEqual(model.setup(data, 0, -1), (None, "4h-Trend fehlt"))
        report = study.announce(-49 * H)
        expected = hybrid.ledger()
        with patch.object(hybrid, "regime", return_value={"direction": -1}):
            study.advance(report, data, {}, 0, H)
            with patch.object(model, "setup", return_value=(105, "entry")):
                hybrid.advance(expected, "hybrid", data, 0, -1, 0, [-1])
            self.assertEqual(report["books"]["exception"], expected)
            self.assertIsNone(report["books"]["control"]["position"])
            pos = expected["position"]
            self.assertEqual(pos["at"], 0)
            self.assertAlmostEqual(pos["entry"], 100 * (1 - model.SLIP))
            self.assertEqual(len(report["signals"]["additionalOpened"]), 1)
            for t, rate in ((H, .001), (2 * H, .002)):
                study.advance(report, data, {t: rate}, t, t + H)
                hybrid.advance(expected, "hybrid", data, t, -1, rate, [])
                if expected["trades"]:
                    expected["trades"][-1]["unverifiedFundingHours"] = []
                self.assertEqual(report["books"]["exception"], expected)
        trade, = expected["trades"]
        self.assertEqual(trade["exitBar"], 2 * H)
        self.assertAlmostEqual(trade["exit"], 110 * (1 + model.SLIP))
        self.assertGreater(trade["funding"]["compound"], 0)

    def test_exception_is_strict_and_uses_only_completed_hours(self):
        data = bars()
        result = model.setup(data, 0, -1)
        self.assertEqual(study.exception_stop(data, 0, -1, result), 105)
        self.assertIsNone(study.exception_stop(data, 0, 0, result))
        self.assertIsNone(study.exception_stop(data, 0, 1, result))
        self.assertIsNone(study.exception_stop(data, 0, -1, (None, "Bestätigung fehlt")))
        for pull, confirm in (((100, 105, 99, 100), data[-H]),
                              (data[-2*H], (100, 101, 96, 99))):
            changed = dict(data, **{})
            changed[-2*H], changed[-H] = pull, confirm
            self.assertIsNone(study.exception_stop(changed, 0, -1, result))
        data[0] = (100, 100000, 1, 100000)
        self.assertEqual(study.exception_stop(data, 0, -1, result), 105)

    def test_equal_accounts_without_exception_even_across_regime_exit(self):
        data = bars()
        report = study.announce(-49 * H)
        with patch.object(hybrid, "regime", return_value={"direction": 1}), \
             patch.object(model, "setup", return_value=(90, "entry")), \
             patch.object(model, "trail", return_value=90):
            study.advance(report, data, {}, 0, H)
            self.assertEqual(report["books"]["control"], report["books"]["exception"])
        with patch.object(hybrid, "regime", return_value={"direction": 0}):
            study.advance(report, data, {H: .001}, H, 2 * H)
        self.assertEqual(report["books"]["control"], report["books"]["exception"])
        self.assertEqual(report["books"]["control"]["trades"][0]["exitReason"], "regimeAtOpen")

    def test_occupied_and_invalid_open_are_not_additional_entries(self):
        data = bars()
        report = study.announce(-49 * H)
        with patch.object(hybrid, "regime", return_value={"direction": -1}):
            data[0] = (106, 107, 104, 106)
            study.advance(report, data, {}, 0, H)
            self.assertEqual(len(report["signals"]["invalidOpen"]), 1)
            data[0] = (100, 102, 97, 99)
            book = report["books"]["exception"]
            book["position"] = {"at": -H, "entry": 100, "stop": 110,
                                "qty": {"compound": 1, "fixed": 1}, "fundingPerBTC": 0}
            book["sign"] = -1
            study.advance(report, data, {}, 0, H)
        self.assertEqual(len(report["signals"]["occupied"]), 1)
        self.assertEqual(len(report["signals"]["additionalOpened"]), 0)

    def test_prior_exception_position_records_displaced_standard_entry(self):
        data = {i * H: (100, 103, 95, 100) for i in range(-24, 6)}
        data[-20 * H] = (100, 103, 90, 100)
        data[-12 * H] = (100, 112, 95, 100)
        data[H] = (100, 108, 98, 105)
        data[2 * H] = (94, 97, 93, 96)
        data[3 * H] = (95, 96, 89, 90)
        data[4 * H] = (91, 94, 88, 90)
        report = study.announce(-24 * H)

        self.assertEqual(model.setup(data, 3 * H, -1), (None, "4h-Trend fehlt"))
        self.assertEqual(study.exception_stop(data, 3 * H, -1,
                                              model.setup(data, 3 * H, -1)), 108)
        self.assertEqual(model.setup(data, 4 * H, -1), (97, "Signal bestätigt"))
        with patch.object(hybrid, "regime", return_value={"direction": -1}):
            study.advance(report, data, {}, 3 * H, 4 * H)
            self.assertEqual(report["books"]["exception"]["position"]["at"], 3 * H)
            study.advance(report, data, {}, 4 * H, 5 * H)

        self.assertEqual(report["books"]["control"]["position"]["at"], 4 * H)
        self.assertEqual(report["books"]["control"]["position"]["stop"], 97)
        self.assertEqual(report["books"]["exception"]["position"]["at"], 3 * H)
        self.assertEqual(report["signals"]["occupied"], [])
        self.assertEqual(len(report["signals"]["additionalOpened"]), 1)
        self.assertEqual(report["signals"]["displacedStandardEntries"], [{
            "hour": 4 * H, "direction": -1,
            "reason": "prior_exception_position_occupied", "observedAt": 5 * H,
        }])

        same_bar_data = dict(data)
        same_bar_data[4 * H] = (91, 98, 88, 90)
        same_bar_report = study.announce(-24 * H)
        with patch.object(hybrid, "regime", return_value={"direction": -1}):
            study.advance(same_bar_report, same_bar_data, {}, 3 * H, 4 * H)
            study.advance(same_bar_report, same_bar_data, {}, 4 * H, 5 * H)
        same_bar_control = same_bar_report["books"]["control"]
        self.assertIsNone(same_bar_control["position"])
        self.assertEqual(same_bar_control["trades"][0]["entryBar"], 4 * H)
        self.assertEqual(same_bar_control["trades"][0]["side"], -1)
        self.assertEqual(len(same_bar_report["signals"]["displacedStandardEntries"]), 1)

    def test_exhausted_risk_is_not_counted_as_opened(self):
        data = bars()
        report = study.announce(-49 * H)
        report["books"]["exception"]["compound"]["balance"] = 0
        with patch.object(hybrid, "regime", return_value={"direction": -1}):
            study.advance(report, data, {}, 0, H)
        self.assertEqual(len(report["signals"]["additionalCandidates"]), 1)
        self.assertEqual(len(report["signals"]["riskExhausted"]), 1)
        self.assertEqual(report["signals"]["additionalOpened"], [])

    def test_regime_exit_records_unknown_funding_for_both(self):
        data = bars()
        report = study.announce(-49 * H)
        with patch.object(hybrid, "regime", return_value={"direction": 1}), \
             patch.object(model, "setup", return_value=(90, "entry")), \
             patch.object(model, "trail", return_value=90):
            study.advance(report, data, {}, 0, H)
        with patch.object(hybrid, "regime", return_value={"direction": 0}):
            study.advance(report, data, {}, H, 2 * H)
        for book in report["books"].values():
            self.assertEqual(book["trades"][0]["unverifiedFundingHours"], [H])
        self.assertFalse(study.results(report)["control"]["fundingVerified"])
        self.assertEqual(report["books"]["control"], report["books"]["exception"])

    def test_future_candles_do_not_change_first_hour(self):
        data = bars()
        altered = dict(data)
        altered[H] = (1000, 2000, 1, 1500)
        one = study.announce(-49 * H)
        two = copy.deepcopy(one)
        with patch.object(hybrid, "regime", return_value={"direction": -1}):
            study.advance(one, data, {}, 0, H)
            study.advance(two, altered, {}, 0, H)
        self.assertEqual(one, two)

    def test_control_matches_existing_hybrid_even_at_exception(self):
        data = bars()
        report = study.announce(-49 * H)
        reference = hybrid.ledger()
        with patch.object(hybrid, "regime", return_value={"direction": -1}):
            for t in (0, H, 2 * H):
                signals = [s for s in (1, -1) if model.setup(data, t, s)[0] is not None]
                study.advance(report, data, {t: .001}, t, t + H)
                previous = reference["position"]
                count = len(reference["trades"])
                hybrid.advance(reference, "hybrid", data, t, -1, .001, signals)
                if previous and len(reference["trades"]) > count:
                    reference["trades"][-1]["unverifiedFundingHours"] = previous.get("unverifiedFundingHours", [])
                self.assertEqual(report["books"]["control"], reference)

    def test_prepublication_guard_and_dynamic_future_announcement(self):
        now = 100 * H + 1234
        state = study.update(None, now)
        self.assertGreaterEqual(state["start"] - now, 48 * H)
        self.assertEqual(state["end"] - state["start"], 28 * study.DAY)
        self.assertEqual(state["through"], state["start"])
        publication = {"commit": "a" * 40, "committedAt": now + 1000}
        with self.assertRaisesRegex(ValueError, "publication"):
            study.update(state, state["start"], None)
        for timestamp in (state["start"], now - 2000, state["start"] + H):
            with self.assertRaisesRegex(ValueError, "publication"):
                study.update(state, state["start"], dict(publication, committedAt=timestamp))
        with patch.object(model, "read", return_value=[{"ts": now, "fundingTime": 110*H,
                                                        "instId": model.SYMBOL}]):
            scheduled = study.update(state, now + 2000, publication)
        self.assertEqual(scheduled["publication"], publication)
        self.assertEqual(scheduled["fundingSchedules"], [[now + 2000, 110*H]])

    def test_schedule_records_actual_local_observation_not_exchange_timestamp(self):
        state = study.announce(0)
        publication = {"commit": "a" * 40, "committedAt": 1000}
        with patch.object(model, "read", return_value=[{"ts": H, "fundingTime": 8*H,
                                                        "instId": model.SYMBOL}]):
            scheduled = study.update(state, 2*H, publication, clock=lambda: 2*H + 25000)
        self.assertEqual(scheduled["fundingSchedules"], [[2*H + 25000, 8*H]])
        self.assertEqual(scheduled["asOf"], 2*H + 25000)
        self.assertFalse(model.funding_for_hour(2*H, {}, scheduled["fundingSchedules"])[1])

    def test_gaps_atomic_catchup_and_unknown_funding(self):
        report = study.announce(-49 * H)
        first = report["start"]
        self.assertEqual(first, -H)
        publication = {"commit": "a" * 40, "committedAt": -48 * H}
        old = copy.deepcopy(report["books"])
        with patch.object(model, "series", side_effect=ValueError("incomplete candles")):
            gap = study.update(report, H, publication)
        self.assertEqual(gap["phase"], "blocked")
        self.assertEqual(gap["books"], old)
        self.assertEqual(gap["signals"]["missingDataHours"], 2)
        data = bars()
        with patch.object(model, "series", return_value=data), \
             patch.object(model, "funding", return_value={}), \
             patch.object(model, "read", return_value=[{"ts": H, "fundingTime": 8*H, "instId": model.SYMBOL}]), \
             patch.object(hybrid, "regime", return_value={"direction": -1}):
            recovered = study.update(gap, 2*H, publication)
        self.assertEqual(recovered["through"], 2 * H)
        self.assertEqual(recovered["signals"]["missingDataHours"], 0)
        self.assertEqual(len(recovered["gaps"]), 1)
        self.assertEqual(recovered["catchups"][0]["hours"], 3)
        self.assertEqual([row["hour"] for row in recovered["hourly"]], [-H, 0, H])
        self.assertTrue(all(set(row["accounts"]) == set(study.ARMS) for row in recovered["hourly"]))
        self.assertFalse(recovered["results"]["exception"]["fundingVerified"])
        self.assertEqual(recovered["results"]["exception"]["openUnverifiedFundingHours"], [H])

    def test_missing_announced_funding_receipt_blocks_both(self):
        report = study.announce(-49 * H)
        report["fundingSchedules"] = [[-2 * H, 0]]
        publication = {"commit": "a" * 40, "committedAt": -48 * H}
        with patch.object(model, "series", return_value=bars()), \
             patch.object(model, "funding", return_value={}), \
             patch.object(model, "read", return_value=[{"ts": H, "fundingTime": 8*H, "instId": model.SYMBOL}]), \
             patch.object(hybrid, "regime", return_value={"direction": -1}):
            blocked = study.update(report, H, publication)
        self.assertEqual(blocked["through"], report["through"])
        self.assertEqual(blocked["books"], report["books"])
        self.assertIn("receipt missing", blocked["gaps"][-1]["error"])


if __name__ == "__main__":
    unittest.main()
