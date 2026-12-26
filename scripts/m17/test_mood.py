import math
import unittest
from datetime import datetime, timedelta, timezone

from mood import detect


def bars(values):
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    return [dict(time=(base+timedelta(hours=i)).isoformat(), close=p)
            for i, p in enumerate(values)]


class MoodTest(unittest.TestCase):
    def test_warmup_and_first_confirmation(self):
        labels = detect(bars([100]*26))
        self.assertTrue(all(x['phase'] == 'UNKNOWN' for x in labels[:25]))
        self.assertEqual(labels[24]['raw'], 'RANGING')
        self.assertEqual(labels[25]['phase'], 'RANGING')
        self.assertTrue(labels[25]['changed'])

    def test_trend_and_volatility(self):
        last = detect(bars([100*math.exp(i*.001) for i in range(26)]))[-1]
        self.assertEqual(last['phase'], 'CALM')
        self.assertAlmostEqual(last['trend'], math.exp(.024)-1)
        self.assertAlmostEqual(last['volatility'], math.sqrt(24)*.001)
        self.assertEqual(detect(bars([100, 102]*13))[-1]['phase'], 'NERVOUS')

    def test_crash_and_prefix(self):
        prefix = bars([100]*26 + [90])
        labels = detect(bars([100]*26 + [90, 90, 99]))
        self.assertEqual(detect(prefix), labels[:len(prefix)])
        self.assertEqual(labels[26]['raw'], 'FREE_FALL')
        self.assertEqual(labels[26]['phase'], 'RANGING')
        self.assertEqual(labels[27]['phase'], 'FREE_FALL')
        self.assertTrue(labels[27]['changed'])
        self.assertFalse(labels[28]['changed'])

    def test_interrupted_confirmation(self):
        labels = detect(bars([100]*26 + [94, 100, 94]))
        self.assertEqual([x['raw'] for x in labels[-3:]], ['FREE_FALL', 'NERVOUS', 'FREE_FALL'])
        self.assertEqual(labels[-1]['phase'], 'RANGING')

    def test_invalid(self):
        for p in [0, -1, True, None, 'NaN', 'inf']:
            with self.subTest(p=p), self.assertRaises(ValueError):
                detect(bars([p]))
        with self.assertRaises(ValueError):
            detect([])
        for t in ['2025-01-01T00:00Z', '2025-01-01T02:00Z', '2025-01-01T01:00',
                  '2025-01-01T01:30Z', '2025-01-01T02:00+01:00']:
            with self.subTest(t=t), self.assertRaises(ValueError):
                detect(bars([1]) + [dict(time=t, close=1)])
        with self.assertRaises(ValueError):
            detect([dict(time='2026-12-31T23:00Z', close=1)])
