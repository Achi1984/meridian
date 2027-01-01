import unittest
from dataclasses import replace

from flush import Bar, Funding, HOUR, Signal, flush_signals


def fixture(side=1):
    bars = [Bar(i * HOUR, 100, 101, 99, 100, 10, 100) for i in range(21)]
    if side == 1:
        bars.append(Bar(21 * HOUR, 100, 101, 92, 93, 31, 95))
        bars.append(Bar(22 * HOUR, 93, 102, 92, 102, 10))
    else:
        bars.append(Bar(21 * HOUR, 100, 108, 99, 107, 31, 95))
        bars.append(Bar(22 * HOUR, 107, 108, 98, 98, 10))
    return bars


class FlushTests(unittest.TestCase):
    def test_long_and_short(self):
        self.assertEqual(flush_signals(fixture()), [Signal(21, 22, 1, 2)])
        bars = fixture(-1)
        self.assertEqual(flush_signals(bars), [])
        self.assertEqual(flush_signals(bars, [Funding(20 * HOUR, -.001)]),
                         [Signal(21, 22, -1, 2)])

    def test_strict_body_and_volume_and_inclusive_oi(self):
        bars = fixture()
        for event in (replace(bars[21], close=94),
                      replace(bars[21], volume=30),
                      replace(bars[21], oi=95.001),
                      replace(bars[21], oi=None)):
            with self.subTest(event=event):
                changed = bars.copy()
                changed[21] = event
                self.assertEqual(flush_signals(changed), [])
        bars[17] = replace(bars[17], oi=None)
        self.assertEqual(flush_signals(bars), [])

    def test_previous_true_ranges_and_median_exclude_event(self):
        bars = fixture()
        # A previous close outside the next candle increases its true range.
        bars[0] = replace(bars[0], open=105, high=105, close=105)
        result, = flush_signals(bars)
        self.assertEqual(result.atr, 2.2)
        bars[21] = replace(bars[21], close=93.5)
        self.assertEqual(flush_signals(bars), [])
        bars = fixture()
        for i in range(1, 11):
            bars[i] = replace(bars[i], volume=20)
        self.assertEqual(flush_signals(bars), [])

    def test_confirmation_first_strict_and_one_through_six(self):
        for delay in range(1, 8):
            with self.subTest(delay=delay):
                bars = fixture()[:22]
                for j in range(1, delay):
                    bars.append(Bar((21+j)*HOUR, 100, 101, 99, 101, 10))
                bars.append(Bar((21+delay)*HOUR, 100, 103, 99, 102, 10))
                signals = flush_signals(bars)
                if delay <= 6:
                    self.assertEqual(signals, [Signal(21, 21+delay, 1, 2)])
                else:
                    self.assertEqual(signals, [])
        bars = fixture()
        bars.append(Bar(23*HOUR, 102, 104, 100, 103, 10))
        self.assertEqual(flush_signals(bars), [Signal(21, 22, 1, 2)])

    def test_confirmation_uses_immediately_previous_bar(self):
        bars = fixture()[:22]
        bars.extend([Bar(22*HOUR, 93, 94, 92, 93.5, 10),
                     Bar(23*HOUR, 93.5, 96, 93, 95, 10)])
        self.assertEqual(flush_signals(bars), [Signal(21, 23, 1, 2)])

        bars = fixture(-1)[:22]
        bars.extend([Bar(22*HOUR, 107, 108, 106, 107, 10),
                     Bar(23*HOUR, 107, 108, 104, 105, 10)])
        self.assertEqual(flush_signals(bars, [Funding(20*HOUR, -.001)]),
                         [Signal(21, 23, -1, 2)])

    def test_short_confirmation_and_funding_are_strictly_prior(self):
        bars = fixture(-1)
        self.assertEqual(flush_signals(bars, [Funding(21*HOUR, -.001)]), [])
        self.assertEqual(flush_signals(bars, [Funding(20*HOUR, -.001),
                                              Funding(21*HOUR-1, 0)]), [])
        rates = [Funding(20*HOUR, -.001), Funding(21*HOUR, .001)]
        bars[22] = replace(bars[22], low=99, close=99)
        bars.append(Bar(23*HOUR, 99, 100, 97, 98, 10))
        self.assertEqual(flush_signals(bars, rates), [Signal(21, 23, -1, 2)])

    def test_no_lookahead_and_minimum_history(self):
        bars = fixture()
        self.assertEqual(flush_signals(bars[:22]), [])
        self.assertEqual(flush_signals(bars[1:]), [])
        bars[10] = replace(bars[10], oi=None)
        self.assertEqual(flush_signals(bars), [Signal(21, 22, 1, 2)])

    def test_invalid_inputs_fail_closed(self):
        bars = fixture()
        for index, bar in ((5, replace(bars[5], ts=6*HOUR)),
                           (5, replace(bars[5], volume=float("nan"))),
                           (17, replace(bars[17], oi=0)),
                           (21, replace(bars[21], low=100))):
            with self.subTest(bar=bar):
                changed = bars.copy()
                changed[index] = bar
                with self.assertRaises(ValueError):
                    flush_signals(changed)
        for rates in ([Funding(1, float("nan"))],
                      [Funding(2, -.1), Funding(2, -.1)],
                      [Funding(2, -.1), Funding(1, -.1)]):
            with self.subTest(rates=rates), self.assertRaises(ValueError):
                flush_signals(bars, rates)


if __name__ == "__main__":
    unittest.main()
