import unittest
from btc_funding_carry import CAPITAL, HOUR, PERIOD, START, forward, replay


class CarryTest(unittest.TestCase):
    def test_entry_does_not_collect_past_funding(self):
        rows = [(START, .001, 100, 100, 100), (START+PERIOD, .001, 150, 150, 150)]
        result = replay(rows, START, warmup=[.001]*20)
        self.assertEqual(result["settlementsHeld"], 1)
        self.assertEqual(result["basis"], 0)
        self.assertAlmostEqual(result["funding"], .6)
        self.assertAlmostEqual(result["equity"], CAPITAL+.6-.84-1.26)

    def test_gap_rejected(self):
        with self.assertRaises(ValueError):
            replay([(START,0,100,100,100),(START+2*PERIOD,0,100,100,100)],
                   START, warmup=[0]*20)

    def test_schedule_and_future_prices(self):
        def read(path, after, **kwargs):
            if path.startswith("public/"):
                latest = (after-1)//PERIOD*PERIOD
                return [dict(fundingTime=latest-i*PERIOD, realizedRate="0.00001") for i in range(100)]
            latest = (after-1)//HOUR*HOUR
            return [[latest-i*HOUR, "100", "1"] for i in range(100)]
        self.assertEqual(forward(START+HOUR, read)["phase"], "planned")
        first = forward(START+2*HOUR, read)
        self.assertEqual(first["accounts"]["filtered"]["quantity"], 0)
        self.assertEqual(first["accounts"]["always"]["funding"], 0)
        self.assertGreater(first["accounts"]["always"]["quantity"], 0)


if __name__ == "__main__":
    unittest.main()
