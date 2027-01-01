import unittest

from step3 import BAR, DAY, drawdown, signal, simulate


def flat(days, price):
    return {t: (price,) * 4 for t in range(0, days * DAY, BAR)}


class Step3Test(unittest.TestCase):
    def test_signal(self):
        up = [float(i) for i in range(1, 61)]
        self.assertEqual(signal(up), 1)
        self.assertEqual(signal(up[::-1]), -1)
        self.assertEqual(signal([5.] * 60), 0)
        self.assertEqual(signal([None] + up[1:]), 0)

    def test_short_profit_costs_and_funding(self):
        spot = {(i - 60) * DAY: 200. - i for i in range(61)}
        bars = flat(2, 100.)
        for t in range(DAY, 2 * DAY, BAR):
            bars[t] = (90.,) * 4
        r = simulate(spot, bars, {0: .01, DAY: .01}, 0, 2 * DAY, .001)
        # 2,5 Short ab 00:10; nur Funding an Tag 2 (2,5*90*1 %) wird dem Short gutgeschrieben
        self.assertAlmostEqual(r['final'], 500 - .25 + 25 - .225 + 2.25)
        self.assertEqual(len(r['trades']), 1)

    def test_signal_uses_completed_days_only(self):
        spot = {(i - 60) * DAY: float(i + 1) for i in range(60)}
        spot[0] = -1e9    # laufender Tag darf die Entscheidung am Tag 0 nicht ändern
        r = simulate(spot, flat(1, 100.), {}, 0, DAY, 0.)
        self.assertEqual(r['trades'][0]['side'], 1)

    def test_reversal_and_exit(self):
        spot = {(i - 60) * DAY: float(i + 1) for i in range(60)}
        spot[0] = 1.      # Tag 1: neutral, daher Ausstieg
        r = simulate(spot, flat(2, 100.), {}, 0, 2 * DAY, 0.)
        self.assertEqual(r['trades'][0]['exitAt'], DAY + 2 * BAR)

    def test_final_costs_count_as_drawdown(self):
        spot = {(i - 60) * DAY: float(i + 1) for i in range(60)}
        r = simulate(spot, flat(1, 100.), {}, 0, DAY, .0016)
        self.assertAlmostEqual(r['final'], 499.2)
        self.assertAlmostEqual(drawdown(r['path'], 500), .0016)

    def test_drawdown(self):
        self.assertAlmostEqual(drawdown([(100, 120), (90, 110)], 100), .25)
        self.assertAlmostEqual(drawdown([(90, 120)], 100), .25)


if __name__ == '__main__':
    unittest.main()
