"""Unabhängige Referenz für einen Donchian-Kanalausbruch (nur synthetisch)."""
import unittest


def events(high, low, close, n, m):
    """Liste von (i, 1) für Einstieg und (i, -1) für Ausstieg.

    Flat und close[i] > max(high[i-n:i]) -> Einstieg.
    Long und close[i] < min(low[i-m:i]) -> Ausstieg.
    Keine Nachkäufe, strikte Schwellen, kein Zwangsverkauf am Ende.
    """
    if not (len(high) == len(low) == len(close)):
        raise ValueError("Listen müssen gleich lang sein")
    if n < 1 or m < 1:
        raise ValueError("n und m müssen >= 1 sein")
    out = []
    long = False
    for i in range(n, len(close)):
        if not long:
            if close[i] > max(high[i - n:i]):
                out.append((i, 1))
                long = True
        elif close[i] < min(low[max(0, i - m):i]):
            out.append((i, -1))
            long = False
    return out


class EventsTest(unittest.TestCase):
    def test_entry_and_exit(self):
        c = [10, 10, 10, 11, 12, 12, 9, 9]
        h = [x + 0.5 for x in c]
        lo = [x - 0.5 for x in c]
        self.assertEqual(events(h, lo, c, 3, 2), [(3, 1), (6, -1)])

    def test_strict_thresholds(self):
        h = [5, 5, 5, 5]
        lo = [1, 1, 1, 1]
        self.assertEqual(events(h, lo, [3, 3, 3, 5], 3, 2), [])
        self.assertEqual(events(h, lo, [3, 3, 3, 5.01], 3, 2), [(3, 1)])
        h2 = [5, 5, 5, 6, 6]
        l2 = [4, 4, 4, 4, 4]
        self.assertEqual(events(h2, l2, [5, 5, 5, 7, 4], 3, 2), [(3, 1)])
        self.assertEqual(events(h2, l2, [5, 5, 5, 7, 3.9], 3, 2), [(3, 1), (4, -1)])

    def test_no_pyramiding_and_no_forced_exit(self):
        c = [1, 1, 1, 2, 3, 4, 5]
        self.assertEqual(events(c, c, c, 2, 2), [(3, 1)])

    def test_reentry_after_exit(self):
        c = [1, 1, 2, 0, 0, 0, 1]
        self.assertEqual(events(c, c, c, 2, 2), [(2, 1), (3, -1), (6, 1)])

    def test_short_and_invalid(self):
        self.assertEqual(events([1], [1], [1], 20, 10), [])
        with self.assertRaises(ValueError):
            events([1], [1, 2], [1], 2, 2)


if __name__ == "__main__":
    unittest.main()
