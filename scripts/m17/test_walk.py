import unittest
from datetime import date, timedelta

from walk import walk_forward


def book(gross=0, fees=0, slippage=0, funding=0):
    return dict(gross=gross, fees=fees, slippage=slippage, funding=funding)


def sample(start=date(2022, 1, 1), months=36):
    end = date(start.year + months // 12, 1 + months % 12, 1)
    for i in range((end-start).days):
        day = start + timedelta(days=i)
        yield dict(day=str(day), signal_day=str(day-timedelta(days=1)),
                   series=dict(a=book(), b=book(), hold=book()))


class WalkTests(unittest.TestCase):
    def setUp(self):
        self.rows = list(sample())

    def run_model(self):
        return walk_forward(self.rows, ["b", "a"])

    def test_calendar_and_tie(self):
        x, y = self.run_model()
        self.assertEqual((x["start"], x["end"], x["days"]), ("2024-01-01", "2024-07-01", 182))
        self.assertEqual(x["end"], y["start"])
        self.assertEqual(y["days"], 184)
        self.assertEqual(x["selected"], "a")

    def test_test_winner_cannot_change_prior_selection(self):
        self.rows[0]["series"]["a"] = book(.4)
        self.rows[730]["series"]["b"] = book(.2)
        self.rows[730]["series"]["a"] = book(-.1)
        x, y = self.run_model()
        self.assertEqual([x["selected"], y["selected"]], ["a", "b"])
        self.assertAlmostEqual(x["net"], -.1)
        self.assertAlmostEqual(y["train_net"], .2)
        self.assertAlmostEqual(y["net"], 0)

    def test_actual_costs_and_peak_loss(self):
        self.rows[1]["series"]["a"] = book(.1, .05, .02, .04)
        self.rows[730]["series"]["b"] = book(.10, .02, .01, -.03)
        self.rows[731]["series"]["b"] = book(-.3)
        self.rows[730]["series"]["hold"] = book(-.2, .02, .01, .01)
        x = self.run_model()[0]
        self.assertEqual(x["selected"], "b")
        self.assertAlmostEqual(x["net"], 1.1*.7-1)
        self.assertAlmostEqual(x["dd"], .3)
        self.assertAlmostEqual(x["benchmark"], -.24)
        self.assertAlmostEqual(x["benchmark_dd"], .24)

    def test_coverage(self):
        for rows in [self.rows[1:], self.rows[:-1], self.rows[:730],
                     self.rows[:9]+self.rows[10:], self.rows[:10]+self.rows[9:]]:
            with self.assertRaises(ValueError):
                walk_forward(rows, ["a", "b"])

    def test_cost_fields(self):
        for series in [book(float("nan")), book(fees=-.1), book(-1), book(funding=True), {}]:
            self.rows[5]["series"]["hold"] = series
            with self.assertRaises(ValueError):
                self.run_model()

    def test_timing_and_identity(self):
        self.rows[5]["signal_day"] = self.rows[5]["day"]
        with self.assertRaises(ValueError):
            self.run_model()
        for ids in [["a","hold"], ["a","a"], ["a"], []]:
            with self.assertRaises(ValueError):
                walk_forward(sample(), ids)

    def test_sealed_boundary(self):
        result = walk_forward(sample(date(2024, 1, 1)), ["a","b"])
        self.assertEqual(result[-1]["end"], "2027-01-01")
        with self.assertRaises(ValueError):
            walk_forward([dict(day="2027-01-01")], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
