import importlib.util
import math
from pathlib import Path
import random
import unittest

from algo_ref import entries


PAPER_PATH = Path(__file__).resolve().parents[2] / 'scripts/reversal120/paper.py'
spec = importlib.util.spec_from_file_location('reversal120_paper', PAPER_PATH)
paper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paper)


def bars(count=130):
    return [dict(open=100., high=100., low=99., close=100., volume=1.)
            for _ in range(count)]


def set_signal(series, index):
    series[index - 1].update(open=102., high=102., low=99., close=99., volume=2.)


class AlgoReferenceTests(unittest.TestCase):
    def test_inclusive_bounds_and_lookback(self):
        series = bars()
        set_signal(series, 97)
        set_signal(series, 105)
        self.assertEqual(entries(series, 97, 105), [97, 105])
        self.assertEqual(entries(series, 97, 97), [97])
        self.assertEqual(entries(series, 98, 104), [])
        self.assertEqual(entries(series, 105, 104), [])
        with self.assertRaises(ValueError):
            entries(series, 96, 97)

    def test_spacing_suppresses_seven_bars_but_not_eight(self):
        series = bars()
        for i in (97, 98, 104, 105, 113):
            set_signal(series, i)
        self.assertEqual(entries(series, 97, 113), [97, 105, 113])

    def test_thresholds(self):
        series = bars()
        bar = series[96]
        bar.update(open=102., high=102., close=.995 * 102., volume=1.5)
        self.assertEqual(entries(series, 97, 97), [97])
        for field, value in (
                ('high', math.nextafter(102., -math.inf)),
                ('close', math.nextafter(.995 * 102., math.inf)),
                ('volume', math.nextafter(1.5, -math.inf))):
            with self.subTest(field=field):
                original = bar[field]
                bar[field] = value
                self.assertEqual(entries(series, 97, 97), [])
                bar[field] = original
        bar.update(open=99., close=99.)
        self.assertEqual(entries(series, 97, 97), [])

    def test_median_uses_exactly_96_previous_volumes(self):
        series = bars()
        for bar in series[:48]:
            bar['volume'] = 1.
        for bar in series[48:96]:
            bar['volume'] = 3.
        set_signal(series, 97)
        series[96]['volume'] = 3.
        self.assertEqual(entries(series, 97, 97), [97])
        series[96]['volume'] = math.nextafter(3., -math.inf)
        self.assertEqual(entries(series, 97, 97), [])

    def test_matches_paper_signal_on_seeded_series(self):
        rng = random.Random(3514)
        series = bars(500)
        for bar in series:
            bar.update(open=rng.uniform(98, 102), high=rng.uniform(100, 106),
                       close=rng.uniform(96, 104), volume=rng.uniform(.5, 3))
        for first, last in ((97, 499), (113, 220), (300, 500)):
            expected = []
            for i in range(first, last + 1):
                if (not expected or i >= expected[-1] + 8) and paper.signal(series, i):
                    expected.append(i)
            self.assertEqual(entries(series, first, last), expected)


if __name__ == '__main__':
    unittest.main()
