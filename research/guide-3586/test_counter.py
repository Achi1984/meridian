"""Independent, hand-computed check of #3586. No venue access."""
from unittest import TestCase

from replay import STEP, replay


def bars(side=1):
    raw = [(100, 101, 99, 100)] * 55 + [
        (100, 104, 99, 103),
        (104, 105, 101, 102),
        (102, 104, 102, 103),
        (98, 99, 97, 98),
    ]
    if side == -1:
        raw = [(200-o, 200-l, 200-h, 200-c) for o,h,l,c in raw]
    return [(i*STEP, *ohlc) for i, ohlc in enumerate(raw)]


class Counter(TestCase):
    def test_long_and_short_gap_with_funding(self):
        for side, entry, exit_px, prior in ((1, 104, 98, 103), (-1, 96, 102, 97)):
            # Entry-time payment must neither pay nor disqualify a fresh trade.
            rates = {54*STEP: 0., 56*STEP: .001*side, 58*STEP: .0002}
            trade, = replay(bars(side), rates)
            self.assertEqual(trade['start'], 56*STEP)
            self.assertEqual((trade['side'], trade['entry'], trade['exit']),
                             (side, entry, exit_px))
            self.assertFalse(trade['forced'])
            funding = -side * prior * .0002
            # 19 ordinary ranges of 2 and a breakout range of 5.
            risk = 4.3 + .0016 * entry
            self.assertAlmostEqual(trade['funding'], funding)
            self.assertAlmostEqual(trade['risk'], risk)
            for column, rate in [('net', .0008), ('stress', .0016)]:
                self.assertAlmostEqual(trade[column],
                    (-6 + funding - rate*(entry+exit_px))/risk)

    def test_expensive_funding_blocks(self):
        for side in (-1, 1):
            self.assertEqual(replay(bars(side), {54*STEP: side*.00051}), [])

    def test_last_close_and_stop_precedence(self):
        path = bars()[:57]
        rates = {54*STEP: .0005}
        trade, = replay(path, rates)
        self.assertTrue(trade['forced'])
        self.assertEqual(trade['exit'], 102)
        path[-1] = (56*STEP, 104, 105, 98, 102)
        trade, = replay(path, rates)
        self.assertFalse(trade['forced'])
        self.assertAlmostEqual(trade['exit'], 99.7)
