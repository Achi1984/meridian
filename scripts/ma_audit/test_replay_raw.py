import gzip
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import replay_raw as replay


class ReplayTest(unittest.TestCase):
    def setUp(self):
        first = date(2024, 1, 1)
        coins = [dict(coin=c, first=str(first), last='2024-02-05') for c in 'ABCDE']
        days = {c: {str(first + timedelta(days=i)):
                    [100., 1e6 if c != 'E' else 9e5, [[100., 115., 99., 100.]] * 24]
                    for i in range(36)} for c in 'ABCDE'}
        self.events, self.signals = replay.events_for(days, coins)

    def test_digest_before_parsing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'wrong.gz'
            path.write_bytes(gzip.compress(b'not JSON'))
            with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                replay.load_archive(path)

    def test_slots_and_volume(self):
        self.assertEqual(len(self.signals), 10)
        book, _ = replay.simulate(self.events, 'M15.71 HAUPTTEST')
        self.assertEqual(len(book), 8)
        filtered, _ = replay.simulate(self.events[1:], 'M15.71 Umsatz ab 1 Mio.')
        self.assertEqual(len(filtered), 7)
        self.assertNotIn('E', filtered.coin.tolist())

    def test_stop_and_cost(self):
        books = {k: replay.simulate(self.events, k)[0] for k in replay.CASES}
        for rule in ('M15.70', 'M15.71'):
            high = books[rule + ' doppelte Kosten']
            base = books[rule if rule == 'M15.70' else rule + ' HAUPTTEST']
            self.assertTrue((high.fees > base.fees).all())
            self.assertTrue((base.reason == 'stop').all())
        self.assertTrue((books['M15.71 50 bp je Stopp'].net <
                         books['M15.71 HAUPTTEST'].net).all())
