import json
import unittest
from dataclasses import replace

from closed_candle_confluence import CUTOFF_MS
from pt03_model import (
    LATENCY_BUDGET_MS, MODEL_ID, MODEL_VERSION, PROMPT_SHA256,
    ModelReceipt, compare, freeze_packet,
)
from test_closed_candle_confluence import fixture, snap


def opportunity(n=289, side=1):
    return freeze_packet(snap(fixture(side=side, n=n)))


def receipt(op, action="LONG", latency=1_000, cost=7):
    timestamp = json.loads(op.source_json)["decision_ms"]
    return ModelReceipt(
        op.source_sha256, op.model_input_sha256, MODEL_ID, MODEL_VERSION,
        PROMPT_SHA256, timestamp, timestamp + latency, timestamp + latency,
        action, cost,
    )


class PT03Tests(unittest.TestCase):
    def test_paired_agreement_disagreement_and_all_opportunities(self):
        a, b, c = opportunity(), opportunity(n=290), opportunity(n=291, side=-1)
        result = compare([(a, receipt(a)), (b, receipt(b, "SHORT")), (c, None)])
        self.assertEqual(result["opportunities"], 3)
        self.assertEqual(result["disagreements"], 2)
        self.assertEqual(result["label_matrix"]["LONG"]["LONG"], 1)
        self.assertEqual(result["label_matrix"]["SHORT"]["SKIP"], 1)
        self.assertEqual(result["known_cost_micro_usdt"], 14)
        self.assertEqual(result["unknown_cost_count"], 1)
        self.assertFalse(result["cost_complete"])
        self.assertFalse(result["profitability_assessed"])
        self.assertFalse(result["execution_authorized"])
        json.dumps(result, allow_nan=False)

    def test_model_has_no_deterministic_answer(self):
        op = opportunity()
        view = json.loads(op.model_input_json)
        for key in ("research_label", "reason", "long_score", "short_score"):
            self.assertNotIn(key, view)
        self.assertEqual(view["features"], json.loads(op.source_json)["features"])
        self.assertNotEqual(op.source_sha256, op.model_input_sha256)

    def test_hash_canonical_immutable_binding(self):
        packet = snap(fixture())
        op = freeze_packet(packet)
        reverse = dict(reversed(list(packet.items())))
        self.assertEqual(op.source_sha256, freeze_packet(reverse).source_sha256)
        packet["features"]["close"] += 45
        self.assertNotEqual(op.source_sha256, freeze_packet(packet).source_sha256)
        self.assertNotEqual(json.loads(op.source_json)["features"]["close"],
                            packet["features"]["close"])

    def test_wrong_hash_version_prompt_or_sent_time(self):
        op = opportunity()
        valid = receipt(op)
        for bad in (replace(valid, source_sha256="wrong"),
                    replace(valid, model_input_sha256="wrong"),
                    replace(valid, model_id="other"),
                    replace(valid, model_version="changed"),
                    replace(valid, prompt_sha256="changed"),
                    replace(valid, sent_ms=valid.sent_ms+1)):
            with self.subTest(bad=bad):
                row = compare([(op, bad)])["rows"][0]
                self.assertEqual(row["receipt_status"], "identity_mismatch")
                self.assertEqual(row["model_label"], "SKIP")
                self.assertIsNone(row["cost_micro_usdt"])

    def test_late_response_cost_kept_and_skipped(self):
        op = opportunity()
        row = compare([(op, receipt(op, latency=LATENCY_BUDGET_MS+1))])["rows"][0]
        self.assertEqual(row["receipt_status"], "late")
        self.assertEqual(row["model_label"], "SKIP")
        self.assertEqual(row["cost_micro_usdt"], 7)

    def test_exact_deadline_accepted(self):
        op = opportunity()
        row = compare([(op, receipt(op, latency=LATENCY_BUDGET_MS))])["rows"][0]
        self.assertEqual(row["receipt_status"], "accepted")
        self.assertEqual(row["response_available_latency_ms"], LATENCY_BUDGET_MS)

    def test_received_before_deadline_but_available_after_is_late(self):
        op = opportunity()
        valid = receipt(op)
        bad = replace(valid, available_ms=valid.sent_ms+LATENCY_BUDGET_MS+1)
        row = compare([(op, bad)])["rows"][0]
        self.assertEqual(row["receipt_status"], "late")

    def test_invalid_times_and_protected_response(self):
        op = opportunity()
        valid = receipt(op)
        for bad in (replace(valid, received_ms=valid.sent_ms-1),
                    replace(valid, available_ms=valid.received_ms-1),
                    replace(valid, available_ms=CUTOFF_MS)):
            row = compare([(op, bad)])["rows"][0]
            self.assertEqual(row["receipt_status"], "invalid_or_protected_time")
            self.assertEqual(row["model_label"], "SKIP")
            self.assertIsNone(row["cost_micro_usdt"])

    def test_malformed_label_cost_retained(self):
        op = opportunity()
        row = compare([(op, receipt(op, "BUY NOW"))])["rows"][0]
        self.assertEqual(row["receipt_status"], "invalid_label")
        self.assertEqual(row["model_label"], "SKIP")
        self.assertEqual(row["cost_micro_usdt"], 7)

    def test_unknown_cost_not_zero(self):
        op = opportunity()
        report = compare([(op, receipt(op, cost=None))])
        self.assertEqual(report["unknown_cost_count"], 1)
        self.assertFalse(report["cost_complete"])
        self.assertIsNone(report["rows"][0]["cost_micro_usdt"])
        self.assertTrue(compare([(op, receipt(op, cost=0))])["cost_complete"])

    def test_reject_duplicate_same_bar(self):
        op = opportunity()
        with self.assertRaises(ValueError):
            compare([(op, receipt(op)), (op, None)])

    def test_reject_unsafe_packet_and_inconsistent_baseline(self):
        packet = snap(fixture())
        for patch in ({"data_kind": "real"}, {"execution_authorized": True},
                      {"decision_ms": CUTOFF_MS}, {"session_start_ms": CUTOFF_MS},
                      {"research_label": "SHORT"},
                      {"future_price": 123}):
            with self.assertRaises(ValueError):
                freeze_packet(dict(packet, **patch))

    def test_reject_deadline_crossing_next_interval(self):
        packet = snap(fixture())
        packet["decision_ms"] = packet["bar_end_ms"] + 15*60*1000 - LATENCY_BUDGET_MS
        with self.assertRaises(ValueError):
            freeze_packet(packet)


if __name__ == "__main__":
    unittest.main()
