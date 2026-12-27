import unittest
from unittest.mock import patch
from replay import *
from fetch import download


class GB(unittest.TestCase):
    def setUp(self):
        self.f = pd.DataFrame(
            dict(
                s=["B", "A", "C", "D"],
                start=[10, 10, 11, 15],
                end=[14, 10, 13, 16],
                coin=[-0.05, -0.03, -0.01, -0.02],
                rank=[-0.04, -0.02, -0.01, -0.02],
                turn=[1, 2, 1, 1],
                d=-1,
                r=[0.018, -0.015, 0.018, 0.018],
                funding=0.0,
            )
        )

    def test_choice(self):
        self.assertEqual(account(pick(self.f)).s.tolist(), ["B", "D"])
        for key in ("turn", "alpha"):
            self.assertEqual(account(pick(self.f, key)).s.tolist(), ["A", "C", "D"])

    def test_tie(self):
        self.f.loc[0, "rank"] = -0.02
        self.assertEqual(pick(self.f).iloc[0].s, "A")

    def test_future_not_read(self):
        a = pick(self.f)
        self.f["r"] = -self.f.r
        self.f["end"] += 5
        self.assertListEqual(a.s.tolist(), pick(self.f).s.tolist())

    def test_relative(self):
        self.assertEqual(
            pick(self.f).s.tolist(),
            pick(self.f.assign(rank=self.f.coin + 2)).s.tolist(),
        )

    def test_random(self):
        eq, count = random_paths(self.f, 2025)
        self.assertTrue((eq == random_paths(self.f, 2025)[0]).all())
        self.assertTrue(0.47 < (count == 2).mean() < 0.53)
        for key, n in [("rank", 2), ("alpha", 3)]:
            x = account(pick(self.f, key))
            np.testing.assert_allclose(eq[count == n], 1000 * (1 + net(x)).prod())

    def test_endpoint(self):
        self.f.loc[0, "end"] = 15
        self.assertEqual(len(account(pick(self.f))), 1)

    def test_locked(self):
        for fn, args in [
            (prices, ("BTC", 2027)),
            (rates, ("BTC", 2027)),
            (build, (2027,)),
            (evaluate, (2027,)),
            (download, (2027, [])),
            (check, ([minute("2027-01-01")],)),
        ]:
            with self.assertRaises(ValueError):
                fn(*args)

    def test_maker_cost(self):
        f = self.f.iloc[:1].assign(reason="tp")
        self.assertAlmostEqual(
            maker_result(f)["final"],
            1000 * (1 + 0.018 - 0.0002 - 0.0008 * 0.982),
            places=4,
        )

    def fixture(self):
        t = np.arange(52) + minute("2025-11-01")
        a = pd.DataFrame(
            dict(
                open=100.0,
                high=101.0,
                low=99.0,
                close=100.0,
                volume=1.0,
                taker_buy_volume=0.5,
            ),
            index=t,
        )
        a.loc[t[30], ["low", "close", "volume"]] = [97.0, 98.0, 5.0]
        a.loc[t[31], ["open", "low", "high", "close"]] = [97.9, 95.0, 98.1, 97.0]
        b = pd.Series(0.0, index=t)
        return t, a, b

    def run_sample(self, t, a, b):
        with patch("replay.prices", return_value=a), patch(
            "replay.rates", return_value=(t[:1], np.array([0.01]))
        ):
            return [pd.DataFrame(x, columns=COLS) for x in make("TEST", 2025, 1, b, b)]

    def test_reversal(self):
        t, a, b = self.fixture()
        f, r, m = self.run_sample(t, a, b)
        self.assertEqual(f.start.iloc[0], t[31])
        self.assertEqual(r.start.iloc[0], t[36])
        self.assertEqual(r.d.iloc[0], 1)
        self.assertFalse(f.accel.iloc[0])
        self.assertEqual(f.reason.iloc[0], "tp")
        self.assertEqual(m.reason.iloc[0], "stop")
        self.assertGreater(m.end.iloc[0], t[31])

    def test_maker_touch_not_fill(self):
        t, a, b = self.fixture()
        a.loc[t[31], "high"] = 98.0
        self.assertEqual(self.run_sample(t, a, b)[2].reason.iloc[0], "miss")

    def test_postonly(self):
        t, a, b = self.fixture()
        a.loc[t[31], "open"] = 98.0
        self.assertEqual(self.run_sample(t, a, b)[2].reason.iloc[0], "miss")

    def test_volume(self):
        t, a, b = self.fixture()
        a.loc[t[29], "volume"] = 2.0
        self.assertTrue(self.run_sample(t, a, b)[0].accel.iloc[0])
