"""Independent, synthetic M19.103 quote attribution checks. No external I/O."""
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from quality import decompose


class TestExitQuote(unittest.TestCase):
    def setUp(self):
        self.lock = int(datetime(2027, 1, 1, tzinfo=ZoneInfo('Europe/Vienna')).timestamp()*1000)
        self.t = self.lock - 60000
        self.trade = dict(exit=self.t, bid=100.25, qty=4)
        self.detail = dict(benchmark_open=100, execution_residual_usdt=1)
        self.book = dict(last=self.t, quote=self.t, bid=100.5, ask=101.5)

    def test_exact_book_only_and_ten_second_boundary(self):
        other = dict(self.book, last=self.t-1, quote=self.t-1, bid=99)
        for age in (0, 10000):
            with self.subTest(age=age):
                book = dict(self.book, quote=self.t-age)
                r = decompose(self.trade, self.detail, [other, book])
                self.assertAlmostEqual(r['move_usdt'], 4)
                self.assertAlmostEqual(r['spread_usdt'], -2)
                self.assertAlmostEqual(r['depth_usdt'], -1)
                self.assertAlmostEqual(sum(r[k] for k in ('move_usdt', 'spread_usdt', 'depth_usdt')), 1)

    def test_no_interpolation_or_duplicate_resolution(self):
        for samples in ([], [dict(self.book, last=self.t+1)], [self.book, self.book.copy()]):
            with self.subTest(samples=samples):
                self.assertIsNone(decompose(self.trade, self.detail, samples))

    def test_stale_future_or_invalid_book(self):
        for change in (dict(quote=self.t-10001), dict(quote=self.t+1),
                       dict(bid=0), dict(ask=100.5), dict(ask=100),
                       dict(bid=float('nan')), dict(ask=float('inf'))):
            with self.subTest(change=change):
                self.assertIsNone(decompose(self.trade, self.detail, [dict(self.book, **change)]))

    def test_vienna_cutoff(self):
        for ts in (self.lock-1, self.lock, self.lock+1):
            with self.subTest(ts=ts):
                r = decompose(dict(self.trade, exit=ts), self.detail,
                              [dict(self.book, last=ts, quote=ts)])
                self.assertEqual(r is None, ts >= self.lock)
