"""Accounting and time boundaries, no live exchange required."""
import unittest
from unittest.mock import Mock

from gates120 import (BAR, DAY, HOUR, entry_block, funding_gate, init_wall,
                      load_settlements, mark_wall, size_cap)


class RiskTest(unittest.TestCase):
    def test_day(self):
        wall = init_wall()
        self.assertIsNone(mark_wall(wall, DAY-BAR, 970.01))
        self.assertEqual(mark_wall(wall, DAY, 970), 'daily')
        self.assertEqual(mark_wall(wall, DAY, 970), 'daily')
        self.assertEqual(entry_block(wall, DAY, DAY, 0, DAY), 'daily')
        self.assertEqual(wall['daily_halts'], 1)
        self.assertIsNone(mark_wall(wall, DAY+BAR, 950))
        self.assertEqual(wall['day_start'], 970)
        self.assertEqual(mark_wall(wall, DAY+2*BAR, 940), 'daily')
        self.assertEqual(mark_wall(wall, DAY+3*BAR, 1000), 'daily')
        self.assertEqual(wall['daily_halts'], 2)

    def test_peak(self):
        wall = init_wall()
        mark_wall(wall, BAR, 1200)
        self.assertEqual(mark_wall(wall, DAY, 1020), 'halt')
        self.assertEqual(mark_wall(wall, DAY+BAR, 1300), 'halt')
        self.assertEqual(entry_block(wall, DAY+BAR, DAY+BAR, 0, DAY+BAR), 'halt')
        self.assertFalse(init_wall()['halted'])

    def test_marks(self):
        wall = init_wall()
        mark_wall(wall, DAY, 1000)
        for t, equity in [(BAR, 1000), (DAY+1, 1000), (DAY, 999), (DAY+BAR, float('nan'))]:
            with self.assertRaises(ValueError):
                mark_wall(wall, t, equity)

    def test_entry(self):
        wall = init_wall()
        self.assertEqual(entry_block(wall, DAY, DAY, 0, DAY), 'unmarked')
        mark_wall(wall, DAY, 1000)
        for lag, slots, age, reason in [
                (600000, 2, 30000, None), (600001, 0, 0, 'late'), (-1, 0, 0, 'late'),
                (0, 3, 0, 'capacity'), (0, 0, 30001, 'stale book'),
                (0, 0, -1001, 'stale book')]:
            now = DAY+lag
            self.assertEqual(entry_block(wall, DAY, now, slots, now-age), reason)

    def test_size(self):
        self.assertEqual(size_cap('fixed', 1000, 900), 200)
        self.assertAlmostEqual(size_cap('fixed', 1000, 10)*1.0002, 10)
        for side, exit_ratio in [('long', .92), ('short', 1.08)]:
            amount = size_cap('adaptive', 1000, 900, .08, side)
            self.assertAlmostEqual(amount*(.08+.0002+exit_ratio*.0007), 5)
        for dist in [None, .009, .08001, float('nan')]:
            with self.assertRaises(ValueError):
                size_cap('adaptive', 1000, 900, dist)


class CarryTest(unittest.TestCase):
    def test_normalization(self):
        for hours in (1, 2, 4, 6, 8):
            rows = [(t, -.001*hours/8) for t in range(0, DAY, hours*HOUR)]
            self.assertIsNone(funding_gate('short', DAY, rows)['block'])
            rows[-1] = rows[-1][0], -.002*hours/8
            result = funding_gate('short', DAY, rows)
            self.assertEqual(result['block'], 'funding costly')
            self.assertAlmostEqual(result['latest8'], .002)
            self.assertIsNone(funding_gate('long', DAY, rows)['block'])

    def test_mean_and_cutoff(self):
        rows = [(0, .003), (8*HOUR, .003), (16*HOUR, 0)]
        result = funding_gate('long', DAY, rows)
        self.assertEqual(result['block'], 'funding costly')
        self.assertAlmostEqual(result['mean8'], .002)
        self.assertEqual(result, funding_gate('long', DAY, rows+[(DAY, -.01), (DAY+HOUR, .05)]))

    def test_incomplete(self):
        rows = [(0, 0), (8*HOUR, 0), (16*HOUR, 0)]
        for bad in [None, [], rows[:-1], rows+[rows[-1]], rows[1:]+[(4*HOUR, 0)],
                    rows[1:]+[(0, float('nan'))]]:
            self.assertEqual(funding_gate('short', DAY, bad)['block'], 'funding unknown')
        self.assertTrue(funding_gate('long', DAY+BAR, rows)['block'])

    def test_public_source(self):
        feed = Mock()
        feed.instruments.return_value = {'X': 'X-USDT-SWAP'}
        r = dict(instId='X-USDT-SWAP', fundingTime=str(HOUR), realizedRate='0.001', fundingRate='0.1')
        feed._get.return_value = [r, dict(r, fundingTime=str(DAY))]
        self.assertEqual(load_settlements(feed, 'X', DAY), [(HOUR, .001)])
        feed._get.return_value = [dict(r, instId='Y-USDT-SWAP')]
        self.assertEqual(load_settlements(feed, 'X', DAY), [])
        feed._get.side_effect = ValueError('offline')
        self.assertEqual(load_settlements(feed, 'X', DAY), [])


if __name__ == '__main__':
    unittest.main()
