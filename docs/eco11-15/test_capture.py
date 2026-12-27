import unittest
from dataclasses import replace
from capture import DAY, Quote, inspect_pair


class CaptureTest(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c = self.stream = tuple(
            Quote('TEST_ALGO', i, DAY + tx, DAY + rx, bid, 3, ask, 2)
            for i, tx, rx, bid, ask in [(1, 10, 15, 99, 101), (2, 33, 75, 96, 103),
                                        (3, 80, 85, 10, 11)])

    def check(self, **args):
        defaults = dict(symbol='TEST_ALGO', quotes=self.stream, signal_received=DAY + 35,
                        decision=DAY + 40, arrival=DAY + 60, side='buy', lots=2)
        return inspect_pair(**{**defaults, **args})

    def test_receipt_vs_exchange(self):
        r = self.check()
        self.assertEqual((r['decision_seq'], r['arrival_seq'], r['adverse_ticks_per_lot'],
                          r['top_only_ticks_for_quantity'], r['state']), (1, 2, 2, 206, 'LOCKED'))

    def test_sell(self):
        wld = tuple(replace(q, symbol='TEST_WLD') for q in self.stream)
        self.assertEqual(self.check(symbol='TEST_WLD', quotes=wld, side='sell')['adverse_ticks_per_lot'], 3)
        self.assertIsNone(self.check(lots=3)['top_only_ticks_for_quantity'])

    def test_unchanged_book(self):
        self.assertEqual(self.check(decision=DAY+76, arrival=DAY+79)['adverse_ticks_per_lot'], 0)

    def test_fail_closed(self):
        for stream in [(self.a, self.c), (self.a, self.b), (self.b, self.c),
                       (self.a, self.b, self.b, self.c), (self.a, self.c, self.b)]:
            with self.subTest(stream=stream), self.assertRaises(ValueError):
                self.check(quotes=stream)
        for change in (dict(symbol='WLD'), dict(bid=103), dict(ask_lots=0),
                       dict(seq=True), dict(exchange=DAY+60), dict(received=DAY+1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check(quotes=(self.a, replace(self.b, **change), self.c))
        for change in (dict(signal_received=DAY+41), dict(arrival=DAY+86400000),
                       dict(symbol='ALGO'), dict(lots=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check(**change)

    def test_stale(self):
        tail = replace(self.c, exchange=DAY+800, received=DAY+805)
        with self.assertRaisesRegex(ValueError, 'stale'):
            self.check(quotes=(self.a,self.b,tail), arrival=DAY+700)
