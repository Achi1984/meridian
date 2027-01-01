import unittest
from dataclasses import replace

from special import Payment, Scan, average, carry_entry, carry_watch, gates, sell, ticket


class SpecialTests(unittest.TestCase):
    def setUp(self):
        self.p = [Payment(i * 3600, 1, .00003) for i in range(1, 169)]
        self.now = 168 * 3600
        self.s = Scan(True, True, True, True, 120000, 61, .21, 150, 500, .03, True)

    def test_normalize(self):
        self.assertEqual(average(self.p, 168, self.now), .00024)
        mixed = self.p[:160] + [Payment(self.now, 8, .00024)]
        self.assertEqual(average(mixed, 168, self.now), .00024)
        for series in (self.p[1:], self.p[:-2] + self.p[-1:], self.p[::-1]):
            self.assertIsNone(average(series, 168, self.now))

    def test_entry(self):
        def check(impact):
            return carry_entry(self.p, self.now, impact, .0001, eligible=True,
                               fresh=True, leverage=2)
        self.assertEqual(check(.0005)[0], "HALF")
        self.assertAlmostEqual(check(.0005)[1], .0038/.00072)
        self.assertEqual(check(.0006)[0], "BLOCK")
        self.p[-1] = replace(self.p[-1], rate=-.00001)
        self.assertEqual(check(.0001)[0], "BLOCK")

    def test_carry(self):
        def watch(short=1, margin=.5, wait=None):
            return carry_watch(self.p, self.now, 1, short, margin, wait, fresh=True)
        self.assertEqual(watch(), "HOLD")
        self.assertEqual(watch(0, .5, 59), "WAIT")
        self.assertEqual(watch(0, .5, 60), "CANCEL_UNWIND")
        self.assertEqual(watch(1.03), "CLOSE")
        self.assertEqual(watch(1, .2), "CLOSE")
        self.p[-1] = replace(self.p[-1], rate=-.005)
        self.assertEqual(watch(), "CLOSE")

    def test_gates(self):
        self.assertEqual(gates(self.s), "PASS")
        for field, value in dict(mint_disabled=False, freeze_disabled=None,
                                 extensions_safe=False, liquidity_secured=False,
                                 pool_usd=99999, age_minutes=60, top_ten_share=.25,
                                 trades=501, buyers=149, roundtrip_loss=.05,
                                 clean=False).items():
            self.assertNotEqual(gates(replace(self.s, **{field: value})), "PASS")
        for q in (None, float("nan")):
            self.assertEqual(gates(replace(self.s, roundtrip_loss=q)), "MISSING")

    def test_ticket(self):
        def buy(count, unique=True):
            return ticket(self.s, 60, 1.3, count, -.06, 200, .05,
                          unique=unique, simulation_ok=True)
        self.assertEqual(buy(4), 10)
        self.assertEqual(buy(5), 0)
        self.assertEqual(buy(0, False), 0)

    def test_sell(self):
        self.assertEqual(sell(0, 1, 2, 60, 0), ("SELL_50", 2))
        self.assertEqual(sell(1, 2, 3, 60, 0), ("SELL_25", 3))
        self.assertEqual(sell(2, 4, 2.6, 60, 0)[0], "TRAIL")
        self.assertEqual(sell(0, 1, .65, 60, 0)[0], "STOP")
        self.assertEqual(sell(0, 1, 1, 21600, 0)[0], "TIME")
        self.assertEqual(sell(0, 1, None, 60, 15)[0], "EXIT_ALERT")
