import os, sys, unittest
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decimal import Decimal
import rf_reference as rf

T0 = datetime(2026, 6, 1, tzinfo=timezone.utc)
H = lambda n: T0 + timedelta(hours=n)


class Unlock(unittest.TestCase):
    sup = staticmethod(lambda a, t: {"X": 1000, "Y": None}.get(a))

    def ev(self, **k):
        d = dict(asset="X", announced_at=H(-5), unlock_at=H(10), amount=50)
        d.update(k)
        return d

    def test_pass(self):
        s, c, _ = rf.unlock_candidates([self.ev()], H(0), self.sup, "0.05")
        self.assertEqual(s, rf.PASS)
        self.assertEqual(c[0]["fraction"], Decimal("0.05"))

    def test_future_announcement_excluded(self):
        s, c, _ = rf.unlock_candidates([self.ev(announced_at=H(1))], H(0), self.sup, "0.05")
        self.assertEqual((s, c), (rf.WARN, []))

    def test_announcement_equal_included(self):
        s, c, _ = rf.unlock_candidates([self.ev(announced_at=H(0))], H(0), self.sup, "0.05")
        self.assertEqual(len(c), 1)

    def test_past_unlock_excluded(self):
        s, c, _ = rf.unlock_candidates([self.ev(unlock_at=H(0))], H(0), self.sup, "0.05")
        self.assertEqual(c, [])

    def test_missing_supply_unavailable(self):
        s, c, bad = rf.unlock_candidates([self.ev(asset="Y")], H(0), self.sup, "0.05")
        self.assertEqual(s, rf.UNAVAILABLE)
        self.assertEqual(len(bad), 1)

    def test_missing_amount_unavailable(self):
        s, _, _ = rf.unlock_candidates([self.ev(amount=None)], H(0), self.sup, "0.05")
        self.assertEqual(s, rf.UNAVAILABLE)

    def test_naive_time_unavailable(self):
        s, _, _ = rf.unlock_candidates([self.ev()], datetime(2026, 6, 1), self.sup, "0.05")
        self.assertEqual(s, rf.UNAVAILABLE)

    def test_2027_rejected(self):
        d = datetime(2027, 1, 1, tzinfo=timezone.utc)
        s, _, _ = rf.unlock_candidates([self.ev()], d, self.sup, "0.05")
        self.assertEqual(s, rf.UNAVAILABLE)
        s, _, bad = rf.unlock_candidates([self.ev(unlock_at=d)], H(0), self.sup, "0.05")
        self.assertEqual(s, rf.UNAVAILABLE)

    def test_below_threshold_warn(self):
        s, c, _ = rf.unlock_candidates([self.ev(amount=10)], H(0), self.sup, "0.05")
        self.assertEqual((s, c), (rf.WARN, []))


class Funding(unittest.TestCase):
    def test_signs(self):
        self.assertEqual(rf.funding_cashflow("long", 1000, "0.0001"), Decimal("-0.1"))
        self.assertEqual(rf.funding_cashflow("short", 1000, "0.0001"), Decimal("0.1"))
        self.assertEqual(rf.funding_cashflow("long", 1000, "-0.0001"), Decimal("0.1"))
        self.assertIsNone(rf.funding_cashflow("flat", 1000, "0.0001"))

    def setUp(self):
        self.st = [{"time": H(8 * i), "rate": "0.0001"} for i in range(1, 5)]  # 8,16,24,32

    def test_only_actual_settlements(self):
        # Position von h=1 bis h=17: Settlements bei 8 und 16
        r = rf.settle_funding("short", [(H(1), 1000)], self.st, H(1), H(17))
        self.assertEqual(r, Decimal("0.2"))

    def test_boundary_start_excluded_end_included(self):
        r = rf.settle_funding("long", [(H(0), 1000)], self.st, H(8), H(16))
        self.assertEqual(r, Decimal("-0.1"))

    def test_no_future_knowledge_of_size(self):
        # Vergrößerung erst nach Settlement 8 darf es nicht beeinflussen
        r = rf.settle_funding("long", [(H(0), 1000), (H(9), 5000)], self.st, H(0), H(8))
        self.assertEqual(r, Decimal("-0.1"))
        r = rf.settle_funding("long", [(H(0), 1000), (H(9), 5000)], self.st, H(0), H(16))
        self.assertEqual(r, Decimal("-0.6"))

    def test_flat_before_open(self):
        r = rf.settle_funding("long", [(H(10), 1000)], self.st, H(0), H(16))
        self.assertEqual(r, Decimal("-0.1"))

    def test_missing_rate_none(self):
        st = [{"time": H(8), "rate": None}]
        self.assertIsNone(rf.settle_funding("long", [(H(0), 1000)], st, H(0), H(9)))

    def test_missing_rate_outside_window_ok(self):
        st = [{"time": H(40), "rate": None}] + self.st[:1]
        self.assertEqual(rf.settle_funding("short", [(H(0), 1000)], st, H(0), H(9)), Decimal("0.1"))

    def test_2027_rejected(self):
        self.assertIsNone(rf.settle_funding("long", [(H(0), 1)], [], H(0), datetime(2027, 1, 2, tzinfo=timezone.utc)))


class BreakEven(unittest.TestCase):
    def test_no_fee(self):
        self.assertEqual(rf.net_break_even(1, 1, 0), Decimal("0.5"))
        self.assertEqual(rf.net_break_even(2, 1, 0), Decimal(1) / 3)

    def test_fee_raises_threshold(self):
        p = rf.net_break_even(1, 1, "0.1")
        self.assertEqual(p, Decimal("1.1") / Decimal("2.0"))
        self.assertGreater(p, Decimal("0.5"))
        # Erwartungswert bei p ist 0
        self.assertEqual(p * Decimal("0.9") - (1 - p) * Decimal("1.1"), 0)

    def test_invalid(self):
        for a in [(0, 1, 0), (1, -1, 0), (1, 1, -1), (None, 1, 0), (1, 1, float("nan")), (1, 1, 1), (1, 1, 2)]:
            self.assertIsNone(rf.net_break_even(*a), a)


class Verdict(unittest.TestCase):
    def test_all(self):
        self.assertEqual(rf.verdict("0.4", "0.5", "0.05"), rf.KILL)
        self.assertEqual(rf.verdict("0.52", "0.5", "0.05"), rf.WARN)
        self.assertEqual(rf.verdict("0.5", "0.5", "0.05"), rf.WARN)
        self.assertEqual(rf.verdict("0.55", "0.5", "0.05"), rf.PASS)

    def test_fail_closed(self):
        for a in [(None, 0.5, 0.05), (0.6, None, 0.05), (0.6, 0.5, None), (float("nan"), 0.5, 0.05), (0.6, 0.5, -1), ("x", 0.5, 0.05)]:
            self.assertEqual(rf.verdict(*a), rf.UNAVAILABLE, a)


if __name__ == "__main__":
    unittest.main()
