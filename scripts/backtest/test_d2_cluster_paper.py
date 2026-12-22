import unittest

if __package__:
    from .d2_cluster_paper import UNIVERSE, compare, replay
else:
    from d2_cluster_paper import UNIVERSE, compare, replay


def entry(coin, day=16, stop=110):
    return dict(kind="entry", date=f"2026-12-{day}", coin=coin,
                side="short" if stop > 100 else "long", entry=100, stop=stop)


class D2ClusterTest(unittest.TestCase):
    def test_batch_is_proportional_and_does_not_net_opposite_sides(self):
        rows = [entry(c) for c in ("SOL", "XRP", "DOGE", "BTC", "ETH")] + [entry("AVAX", stop=90)]
        for batch in (rows, reversed(rows)):
            result = replay(batch)
            self.assertAlmostEqual(result["cluster"]["short"]["baseRisk"], .018)
            self.assertAlmostEqual(result["cluster"]["short"]["risk"], .012)
            for x in result["grants"]:
                self.assertAlmostEqual(x["risk"], .004 if x["coin"] in {"SOL", "XRP", "DOGE"} else .006)

    def test_no_future_release_or_resize(self):
        rows = [entry("SOL"), entry("DOGE")]
        later = rows + [entry("XRP", 17), dict(date="2026-12-17", kind="stop", coin="SOL"),
                        entry("AVAX", 18)]
        grants = replay(later)["grants"]
        self.assertEqual(grants[:2], replay(rows)["grants"])
        self.assertEqual(grants[2]["notional"], 0)
        self.assertAlmostEqual(grants[3]["risk"], .006)
        later[3]["kind"] = "exit_at_open"
        self.assertAlmostEqual(replay(later)["grants"][2]["risk"], .006)

    def test_leverage_and_invalid_inputs(self):
        x = replay([entry("XRP", stop=100.1)])["grants"][0]
        self.assertEqual(x["notional"], 2)
        self.assertAlmostEqual(x["risk"], .002)
        for events in ([entry("XRP"), entry("XRP")], [entry("SOL", stop=100)],
                       [entry("SOL", stop=float("nan"))], [entry("XYZ")]):
            with self.assertRaises(ValueError):
                replay(events)

    def test_snapshot_rejects_incomplete_ledger(self):
        coins = {k: {"closedTrades": 0, "open": None} for k in UNIVERSE}
        sample = dict(asOf="2026-12-20T03:46:00Z", forwardStart="2026-12-16",
                      variants={"D2": dict(coins=coins, closedTrades=0)})
        for c in ("DOGE", "SOL", "XRP"):
            coins[c]["open"] = dict(entry(c), since="2026-12-17" if c == "XRP" else "2026-12-16")
        self.assertEqual(compare(sample)["grants"][-1]["risk"], 0)
        self.assertEqual(compare(sample)["cappedActive"], ["DOGE", "SOL"])
        coins["BTC"]["barStatus"] = "gap"
        with self.assertRaises(ValueError):
            compare(sample)
        del coins["BTC"]["barStatus"]
        coins["BTC"]["closedTrades"] = 1
        with self.assertRaises(ValueError):
            compare(sample)
        del coins["BTC"]
        with self.assertRaises(ValueError):
            compare(sample)
