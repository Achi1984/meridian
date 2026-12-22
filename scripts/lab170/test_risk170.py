import unittest
from datetime import datetime, timedelta, timezone
from risk170 import PaperGuard, drills, exit_fill


class GuardTests(unittest.TestCase):
    def test_all_drills(self):
        results = drills()
        self.assertEqual(len(results), 7)
        self.assertTrue(all(x is True for x in results.values()), results)

    def test_stop_touch_gaps_and_miss(self):
        bar = dict(open=100., high=110., low=90.)
        for side, stop, expected in [(1, 90, 90), (-1, 110, 110), (1, 101, 100),
                                     (-1, 99, 100), (1, 89, None), (-1, 111, None)]:
            self.assertEqual(exit_fill(side, stop, bar), expected)

    def test_invalid_inputs(self):
        bar = dict(open=100., high=110., low=90.)
        for side, stop, data in [(True, 1, bar), (0, 1, bar), (1, float('nan'), bar),
                                 (-1, 100, dict(bar, high=99))]:
            self.assertRaises(ValueError, exit_fill, side, stop, data)

    def test_duplicate_ack_keeps_position(self):
        g = PaperGuard()
        t = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.assertEqual(g.request("id", t, t, 1, 100., 90., 2.), "reserved")
        self.assertEqual(g.reply("id", 2.), "filled")
        self.assertRaises(ValueError, g.reply, "id", 1.)
        self.assertEqual(g.quantity, 2.)

    def test_reject_then_reserve(self):
        g = PaperGuard()
        t = datetime(2026, 12, 1, tzinfo=timezone.utc)
        def request(feed=t, stop=105.):
            return g.request('id', t, feed, -1, 100., stop, 1.)
        self.assertEqual(request(t+timedelta(seconds=1)), 'feed')
        self.assertEqual(request(t.replace(tzinfo=None)), 'timezone')
        self.assertEqual(request(stop=95), 'invalid')
        self.assertEqual(request(t-timedelta(seconds=59)), 'reserved')
        self.assertEqual(request(), 'duplicate')
        self.assertRaises(ValueError, g.reply, 'other', 1.)
        self.assertEqual(g.reply('id', 2), 'unreconciled')
        self.assertEqual(request(), 'halt')
        self.assertEqual(g.quantity, 0)
