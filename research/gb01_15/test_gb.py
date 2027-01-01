import unittest
from study import *
from validate import metrics


class Checks(unittest.TestCase):
    def test_lock(self):
        check([LOCK - 1])
        with self.assertRaises(ValueError):
            check([LOCK])

    def test_breakout(self):
        a = pd.DataFrame(
            dict(
                high=[2.0] * 30 + [5],
                low=1.0,
                close=[1.5] * 30 + [3],
                volume=[2.0] * 30 + [5],
            )
        )
        b = pd.Series(np.zeros(31))
        self.assertEqual(signals(a, b).iloc[-1], 1)
        a.loc[30, "close"] = 2
        self.assertEqual(signals(a, b).iloc[-1], 0)
        a.loc[30, "close"] = 0.9
        self.assertEqual(signals(a, b).iloc[-1], -1)
        a.loc[30, "volume"] = 4.99
        self.assertEqual(signals(a, b).iloc[-1], 0)

    def test_ambiguous(self):
        for d in (-1, 1):
            self.assertEqual(
                outcome(*map(np.array, ([100], [102], [98], [100])), 0, d, False),
                (0, -0.015, True, "stop"),
            )

    def test_trailing(self):
        self.assertEqual(
            outcome(
                *map(np.array, ([100, 100], [101.1, 101], [99, 99], [101, 100])),
                0,
                1,
                True
            )[0],
            1,
        )

    def test_gap(self):
        self.assertAlmostEqual(
            outcome(
                *map(np.array, ([100, 97], [100, 98], [100, 96], [100, 97])),
                0,
                1,
                False
            )[1],
            -0.03,
        )

    def test_fee(self):
        a = pd.DataFrame(dict(r=[0.018], d=[1], funding=[0.001]))
        self.assertAlmostEqual(net(a).iloc[0], 0.018 - 0.0008 * 2.018 - 0.001)

    def test_slot(self):
        a = pd.DataFrame(
            dict(
                start=[1, 1, 2, 3],
                end=[1, 2, 3, 4],
                s=["B", "A", "C", "D"],
                btc=True,
                trail=False,
            )
        )
        self.assertEqual(select(a).s.tolist(), ["A", "D"])

    def test_claim(self):
        self.assertEqual(
            round(150.4 * 1.343856**11 * 1.344144**5 * 0.68412, 2), 11654.38
        )

    def test_validation(self):
        x = pd.DataFrame(
            np.random.default_rng(42).normal(0, 0.01, (900, 2)),
            index=pd.date_range("2018-01-01", periods=900, freq="B"),
        )
        a = metrics(x, 41)
        self.assertAlmostEqual(sum(a["weights"].values()), 1)
        x.loc["2020":] *= -1
        self.assertEqual(metrics(x, 41)["weights"], a["weights"])
        x.loc[pd.Timestamp("2027-01-01")] = 0
        with self.assertRaises(ValueError):
            metrics(x, 41)

    def test_liquidations(self):
        from liquidations import annotate

        t = minute("2026-12-21 01:30")
        tape = pd.DataFrame(dict(s=["BCH"], side=["BUY"], minute=[t], usdt=[100]))
        f = pd.DataFrame(dict(s=["BCH", "BCH"], signal=[t, t + 1], d=[1, 1]))
        with self.assertRaises(ValueError):
            annotate(f, tape, {})
        self.assertEqual(
            list(annotate(f, tape, {s: [t, t + 2880] for s in ["BCH", "ONDO", "OP"]})),
            [True, False],
        )
