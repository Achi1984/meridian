import unittest
from engine import *


class Tests(unittest.TestCase):
    def bars(self):
        a = pd.DataFrame(
            dict(
                open=102.0,
                high=104.0,
                low=100.0,
                close=102.0,
                volume=10.0,
                taker_buy_volume=4.0,
            ),
            index=np.arange(60),
        )
        a.loc[30, ["low", "close", "volume"]] = [97.0, 98.0, 30.0]
        a.loc[35, ["low", "close"]] = [98.0, 99.0]
        return a, pd.Series(0.0, index=a.index)

    def test_early(self):
        a, b = self.bars()
        a.loc[29, "close"] = 101.0
        self.assertTrue(definitions(a, b)[1].iloc[29])
        a.loc[30:, "close"] = 105.0
        self.assertTrue(definitions(a, b)[1].iloc[29])
        b.loc[29] = 0.01
        self.assertFalse(definitions(a, b)[1].iloc[29])

    def test_bounce(self):
        a, b = self.bars()
        z, e, r, c, l = definitions(a, b)
        self.assertTrue(z[30] and c[30] and r[35])
        self.assertFalse(r[:35].any())
        for x in (98, 100):
            a.loc[35, "close"] = x
            self.assertFalse(definitions(a, b)[2][35])

    def test_continuation(self):
        a, b = self.bars()
        a.loc[30, "taker_buy_volume"] = 15
        self.assertFalse(definitions(a, b)[3][30])

    def test_no_future(self):
        a, b = self.bars()
        for x, y in zip(definitions(a, b), definitions(a.iloc[:36], b.iloc[:36])):
            pd.testing.assert_series_equal(x.iloc[:36], y)

    def test_diagnostics(self):
        v = diagnostics(np.array([20, 22, 25]), np.array([20, 23, 30]), 50)
        self.assertEqual(v[:4], [3, 1, 3, 1])
        self.assertEqual(v[4:8], [3, 3, 3, 2])

    def test_lock(self):
        for p in ["2027", "2028", "2026-12"]:
            with self.assertRaises(ValueError):
                window(p)
        with self.assertRaises(ValueError):
            read("BTC", ["2027-01"])
        with self.assertRaises(ValueError):
            check([minute("2027-01-01")])

    def data(self):
        return tuple(np.ones(9) * 100 for _ in range(4)) + (
            np.array([0, 4]),
            np.array([0.0, 0.001]),
            np.array([1, 4]),
        )

    def test_dynamic(self):
        d = self.data()
        x = trade(d, 1, dynamic=True)
        self.assertEqual(x[0], 5)
        self.assertAlmostEqual(x[2], -0.001)
        d[1][4] = 104
        self.assertEqual(trade(d, 1, dynamic=True)[4], "stop")

    def test_maker_touch(self):
        d = self.data()
        self.assertIsNone(trade(d, 1, 100))
        d[1][1] = 101
        self.assertIsNone(trade(d, 1, 101))
        d[1][1] = 101.5
        self.assertIsNotNone(trade(d, 1, 101))
        self.assertEqual(d[0][1], 100)

    def test_scheduling(self):
        q = pd.DataFrame(dict(k=[0, 1, 2], s="A", limit=100))
        f, _ = play(q, {"A": self.data()}, "GB32")
        self.assertEqual(len(f), 0)
        f, n = play(q, {"A": self.data()}, "GB18")
        self.assertEqual(n, 1)

    def test_ambiguous(self):
        d = self.data()
        d[1][1] = 103
        d[2][1] = 97
        x = trade(d, 1)
        self.assertTrue(x[5])
        self.assertAlmostEqual(x[1], -0.015)

    def test_rank(self):
        a = pd.DataFrame(dict(k=[1] * 4 + [2], s=list("ABCDA")))
        self.assertEqual(choose(a, "GB29_mid").s.tolist(), ["B", "A"])
        self.assertEqual(choose(a, "GB29_second", "B").s.tolist(), ["C", "A"])

    def test_mark(self):
        d = tuple(np.ones(2880) * 100 for _ in range(4)) + (
            np.array([0]),
            np.array([0.0]),
            np.array([], int),
        )
        d[3][1439] = 99
        f = pd.DataFrame(
            dict(
                s=["A"],
                i=[5],
                j=[1450],
                cost=[0.0016],
                r=[0],
                net=[-0.0016],
                price=[100],
            )
        )
        a = daily(f, np.arange(2880), {"A": d})
        self.assertAlmostEqual(a[0], 0.0092)
        self.assertAlmostEqual(np.prod(1 + a), 0.9984)
