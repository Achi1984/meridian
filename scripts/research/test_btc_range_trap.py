import unittest

from btc_range_trap import BAR, study


def candle(i, o=103, h=110, l=100, c=106):
    return dict(timestamp=i*BAR, open=o, high=h, low=l, close=c, closed=True)


class RangeTrapTest(unittest.TestCase):
    def episode(self, *future, signal_low=99, end=50):
        rows = [candle(i) for i in range(24)]
        rows.append(candle(24, l=signal_low, c=101))
        rows.extend(candle(i, *ohlc) for i, ohlc in enumerate(future, 25))
        return study(rows, 25*BAR, end*BAR)['observations'][0]

    def test_levels_and_signal_bar_excluded(self):
        e = self.episode()
        self.assertEqual((e['group'], e['midpoint'], e['rangeLow'], e['outcome']),
                         ('sweep', 105, 100, 'pending'))
        self.assertEqual(self.episode(signal_low=100)['group'], 'inside_control')

    def test_path_ambiguity_and_open_gaps(self):
        for bar, expected in [((102, 106, 98, 102), 'ambiguous'),
                              ((106, 106, 98, 102), 'midpoint'),
                              ((98, 106, 98, 102), 'lower_low')]:
            e = self.episode(bar)
            self.assertEqual((e['outcome'], e['outcomeKnownAt']), (expected, 26*BAR))

    def test_expiry_and_period_boundary(self):
        quiet = (102, 103, 100, 102)
        self.assertEqual(self.episode(*([quiet]*8))['outcome'], 'expired')
        self.assertEqual(self.episode(quiet, (106, 109, 101, 104), end=26)['outcome'], 'censored')

    def test_missing_and_incomplete_bars(self):
        for invalid in [candle(2), dict(candle(1), closed=False), dict(candle(1), low=120)]:
            with self.assertRaises(ValueError):
                study([candle(0), invalid], 0, 100*BAR)
