import unittest

from paired import CALIBRATION, INITIAL, LOOKBACK, calibration_scale, fixture, run, signals, target


class PairedTests(unittest.TestCase):
    def setUp(self):
        self.bars = fixture()

    def test_decision_lag(self):
        t = CALIBRATION + 1
        changed = self.bars[:t-1] + [(-0.95, -0.95)] * 8
        self.assertEqual(signals(self.bars, t), signals(changed, t))
        self.assertNotEqual(signals(self.bars, t+1), signals(changed, t+1))

    def test_scale_is_frozen(self):
        scale = calibration_scale(self.bars)
        self.assertEqual(scale, calibration_scale(self.bars[:CALIBRATION]))
        def energy(mode):
            return sum(sum(target(signals(self.bars, t), mode, scale))**2
                       for t in range(LOOKBACK + 1, CALIBRATION))
        self.assertAlmostEqual(energy("matched"), energy("cap"))
        self.assertLess(scale, 1)

    def test_joint_limit_and_volatility(self):
        signal = [(0.49, 0.02), (0.49, 0.03)]
        self.assertEqual(target(signal, "cap"), [0.30, 0.30])
        self.assertEqual(target(signal, "defensive"), [0.30, 0.15])
        self.assertEqual(target([(0.49, 0.02), (0, 0)], "cap"), [0.49, 0])

    def test_roundtrip_and_first_loss(self):
        bars = self.bars[:CALIBRATION] + [(0, 0)]
        result = run(bars, "hold")
        cost = 2 * INITIAL * 0.0025 / 1.0025
        self.assertAlmostEqual(result.costs, cost)
        self.assertAlmostEqual(result.net, -cost)
        self.assertAlmostEqual(result.max_drawdown_pct, cost / INITIAL * 100)

    def test_no_risk_signal(self):
        bars = [(-0.01, -0.01)] * (CALIBRATION + 2)
        self.assertEqual(run(bars, "trend").net, 0)
        with self.assertRaises(ValueError):
            run(bars, "matched")

    def test_paired_opportunities_and_stress(self):
        for mode in ("trend", "matched", "cap", "defensive", "hold"):
            ordinary = run(self.bars, mode)
            stressed = run(self.bars, mode, 2)
            self.assertEqual((ordinary.bars, ordinary.joint_signals), (72, 47))
            self.assertEqual(stressed.joint_signals, ordinary.joint_signals)
            self.assertLess(stressed.net, ordinary.net)
            self.assertGreater(stressed.costs, ordinary.costs)
        self.assertLess(run(self.bars, "defensive", 2).net, 0)

    def test_bad_pair(self):
        for bad in [(0,), (float("nan"), 0), (0, -1), (False, 0)]:
            with self.assertRaises(ValueError):
                run(self.bars + [bad], "cap")

    def test_run_enters_only_after_one_full_delay_bar(self):
        # The last calibration close is positive. Its signal cannot capture
        # the 50% rally immediately after calibration, only the next 10%.
        base = [(0.0, 0.0)] * (CALIBRATION - 1) + [(0.01, 0.0)]
        first = base + [(0.5, 0.0)]
        for stress in (1, 2):
            for mode in ("trend", "cap", "defensive"):
                with self.subTest(stress=stress, mode=mode):
                    flat = run(first, mode, stress)
                    self.assertEqual((flat.net, flat.costs), (0, 0))
                    entered = run(first + [(0.1, 0.0)], mode, stress)
                    fees = (490 + 539) * 0.0025 * stress
                    self.assertAlmostEqual(entered.costs, fees)
                    self.assertAlmostEqual(entered.net, 49 - fees)
