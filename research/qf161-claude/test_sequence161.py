import unittest
from sequence161 import MIN, classify, sequence


def book(req, asof=None, rcv=None, bid=100, ask=101):
    return dict(request=req, asof=req if asof is None else asof, received=req+2 if rcv is None else rcv,
                bids=dict(levels=[[bid-i, 1] for i in range(20)]),
                asks=dict(levels=[[ask+i, 1] for i in range(20)]))


class Seq(unittest.TestCase):
    rx = 10*MIN + 10_000

    def test_ok_and_strictly_after(self):
        self.assertEqual(classify(self.rx, [book(self.rx)])[0], 'no_book')  # gleiche ms zählt nicht
        self.assertEqual(classify(self.rx, [book(self.rx+1)])[0], 'ok')

    def test_other_minute_not_used(self):
        self.assertEqual(classify(self.rx, [book(11*MIN+1)])[0], 'no_book')

    def test_same_time_locks(self):
        self.assertEqual(classify(self.rx, [book(self.rx+5), book(self.rx+5, bid=99)])[0], 'same_time')

    def test_late_reply_locks_without_replacement(self):
        r = classify(self.rx, [book(self.rx+5, rcv=11*MIN+1), book(self.rx+9)])
        self.assertEqual(r[0], 'late')

    def test_stale_exchange_time(self):
        self.assertEqual(classify(self.rx, [book(self.rx+9000, asof=self.rx)])[0], 'stale')
        self.assertEqual(classify(self.rx, [book(self.rx+5, asof=self.rx+50)])[0], 'stale')  # nach Empfang

    def test_invalid_first_not_replaced(self):
        bad = book(self.rx+5, bid=101, ask=101)
        self.assertEqual(classify(self.rx, [bad, book(self.rx+20)])[0], 'invalid_book')

    def test_sequence_counts(self):
        out = sequence([self.rx, 20*MIN], [book(self.rx+1)])
        self.assertEqual(out, dict(eligible=2, ok=1, failures={'no_book': 1}))

    def test_no_arbitrary_age_threshold(self):
        self.assertEqual(classify(self.rx,[book(self.rx+9000,asof=self.rx+1)])[0],'ok')

    def test_identical_duplicate(self):
        self.assertEqual(classify(self.rx,[book(self.rx+1)]*2)[0],'ok')

    def test_incomplete(self):
        b=book(self.rx+1)
        b['bids']['levels'].pop()
        self.assertEqual(classify(self.rx,[b])[0],'invalid_book')

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            classify(1.5, [])
        with self.assertRaises(ValueError):
            classify(self.rx, [dict(request='x', asof=1, received=1)])


if __name__ == '__main__':
    unittest.main()
