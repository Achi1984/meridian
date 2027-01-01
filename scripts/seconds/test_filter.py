import unittest
from datetime import datetime

from filter import blocked, evaluate


def ms(iso):
    return int(datetime.fromisoformat(iso + "+00:00").timestamp() * 1000)


class NewsFilterTest(unittest.TestCase):
    def test_inclusive_bounds_and_dst(self):
        for day, hour in (("2026-07-14", "12"), ("2026-11-10", "13")):
            time = ms(f"{day}T{hour}:30")
            for offset, expected in ((-900001, False), (-900000, True), (1800000, True), (1800001, False)):
                self.assertEqual(blocked(time + offset, {day}), expected)
            self.assertFalse(blocked(time, set()))

    def test_ongoing_position_and_signed_net(self):
        rows = [dict(at=ms("2026-11-10T13:14"), bar=ms("2026-11-10T13:30"),
                     gross=3, cost=1, funding=.5, net=2.5),
                dict(at=ms("2026-11-10T13:30"), gross=0, cost=1, funding=-.1, net=-1.1)]
        out = evaluate(rows, "2026-11-03", "2026-11-27", {"2026-11-10"})
        self.assertEqual(out["blocked"], 1)
        self.assertEqual(out["filtered_net"], "2.500000")
        self.assertEqual(out["delta"], "1.100000")

    def test_corrupt_ledger(self):
        with self.assertRaises(ValueError):
            evaluate([dict(at=ms("2026-11-10T13:30"), gross=1, cost=1, funding=0, net=1)],
                     "2026-11-03", "2026-11-27", set())
