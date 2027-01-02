import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from ref import replay

D = 86400


def row(start, end, coin, size=10, kind="active", gross=0.0, cost=0.0):
    return dict(start=start, end=end, coin=coin, size=size, kind=kind, gross=gross, cost=cost)


class T(unittest.TestCase):
    def test_wld_first_on_tie(self):
        r = replay([row(0, 10, "SOL"), row(0, 10, "WLD")])
        self.assertEqual([c for _, c, _ in r], ["WLD", "SOL"])

    def test_same_coin_blocked_end_exclusive(self):
        r = replay([row(0, 10, "WLD"), row(5, 20, "WLD"), row(10, 20, "WLD")])
        self.assertEqual([s for s, _, _ in r], [0, 10])

    def test_size_cap(self):
        r = replay([row(0, 10, "WLD", 60), row(1, 10, "SOL", 41), row(2, 10, "SOL", 40)])
        self.assertEqual([(s, z) for s, _, z in r], [(0, 60), (2, 40)])
        r = replay([row(0, 10, "WLD", 60), row(1, 10, "SOL", 40)])
        self.assertEqual(len(r), 2)

    def test_miss_occupies_60s_not_returned(self):
        r = replay([row(0, 5, "WLD", kind="miss"), row(59, 100, "WLD"), row(60, 100, "WLD")])
        self.assertEqual([s for s, _, _ in r], [60])

    def test_halving(self):
        rows = [row(0, 100, "WLD", gross=1, cost=0), row(200, 300, "SOL", gross=5, cost=0),
                row(3 * D, 3 * D + 10, "WLD", 20), row(3 * D, 3 * D + 10, "SOL", 20)]
        r = replay(rows)
        self.assertEqual(r[2:], [(3 * D, "WLD", 10.0), (3 * D, "SOL", 20)])

    def test_tie_full_and_window(self):
        rows = [row(0, 100, "WLD", gross=5), row(200, 300, "SOL", gross=5),
                row(3 * D, 3 * D + 1, "WLD", 20)]
        self.assertEqual(replay(rows)[-1][2], 20)
        # außerhalb 30 Tage: Ergebnisse zählen nicht
        rows = [row(0, 100, "SOL", gross=5), row(31 * D, 31 * D + 1, "WLD", 20)]
        self.assertEqual(replay(rows)[-1][2], 20)

    def test_same_day_not_counted(self):
        rows = [row(0, 100, "SOL", gross=5), row(200, 300, "WLD", 20)]
        self.assertEqual(replay(rows)[-1][2], 20)

    def test_halved_result_feeds_net(self):
        rows = [row(0, 10, "WLD", gross=4, cost=0), row(D, D + 1, "SOL", gross=3)]
        rows += [row(2 * D, 2 * D + 1, "WLD", gross=10)]
        # Tag 1: WLD 4 > SOL 0 -> voll. Tag 2: SOL 3 voll (SOL 0<4 -> halbiert, net 1.5)
        r = replay(rows)
        self.assertEqual([z for _, _, z in r], [10, 5.0, 10])


if __name__ == "__main__":
    unittest.main()
