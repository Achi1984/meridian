import unittest
from dataclasses import replace
from timely41 import START, BAR, Candle, Quote, Receipt, Evidence, audit


def sample():
    t = START + 97 * BAR
    bars = tuple(Candle(START+i*BAR, START+(i+1)*BAR+100, True) for i in range(97))
    quotes = (Quote(t+200, t+225, 1), Quote(t+320, t+410, 2), Quote(t+470, t+480, 3))
    return Evidence(bars, t+180, t+300, quotes, 3,
                    Receipt(t, t+390, t+400, t+435, 3, 1043, 'FILLED'))


class Timely(unittest.TestCase):
    def setUp(self):
        self.x = sample()
        self.t = self.x.receipt.signal_end

    def reject(self, reason, **changes):
        with self.assertRaisesRegex(ValueError, reason):
            audit((replace(self.x, **changes),))

    def test_decision_is_causal(self):
        row, = audit((self.x,))
        self.assertEqual((row['decision_seq'], row['arrival_seq']), (1, 2))
        self.assertEqual((row['synthetic_ticks'], row['actual_price'], row['state']),
                         (1043, None, 'LOCKED'))

    def test_incomplete(self):
        self.reject('window length', candles=self.x.candles[1:])

    def test_gap(self):
        bars = self.x.candles
        self.reject('window gap', candles=bars[:50]+bars[49:50]+bars[51:])

    def test_unavailable(self):
        bars = self.x.candles
        for patch in [dict(confirmed=False), dict(received=self.t), dict(received=self.t+190)]:
            self.reject('unconfirmed|unavailable', candles=bars[:-1]+(replace(bars[-1], **patch),))

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            audit((self.x, self.x))

    def test_out_of_window(self):
        self.reject('synthetic time', released=1798758000000)

    def test_wrong_decision(self):
        self.reject('decision before', decision=self.x.released)

    def test_unknown_execution(self):
        self.reject('unresolved', receipt=None)
        for patch in [dict(quantity=2), dict(status='PENDING'), dict(price_ticks=0),
                      dict(symbol='SPOT'), dict(signal_end=self.t-BAR)]:
            self.reject('unresolved', receipt=replace(self.x.receipt, **patch))

    def test_reversed_confirmation(self):
        self.reject('execution order', receipt=replace(self.x.receipt, confirmed=self.t+399))

    def test_book(self):
        a,b,c = self.x.quotes
        self.reject('unbounded', quotes=(a,b))
        self.reject('sequence gap', quotes=(a,c))
        self.reject('ambiguous arrival', quotes=(a,replace(b, exchange=self.t+387),c))
        self.reject('ambiguous decision', quotes=(replace(a, received=self.t+299),b,c))
        self.reject('stale book', quotes=(replace(a, exchange=self.t-400),b,c))

    def test_stale_signal(self):
        self.reject('stale signal', receipt=replace(self.x.receipt, arrival=self.t+11000,
                    filled=self.t+11100, confirmed=self.t+11200))
