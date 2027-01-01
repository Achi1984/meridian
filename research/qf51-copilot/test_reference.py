import unittest
from decimal import Decimal as D

from reference import NOMINAL_LIMIT, scaled_net, simulate


def request(name, asset, entry, exit, nominal="100", factor="1", price="100", side=1):
    return {"id": name, "asset": asset, "entry": entry, "exit": exit,
            "nominal": D(nominal), "factor": D(factor), "price": D(price),
            "side": side}


class SyntheticRiskReferenceTest(unittest.TestCase):
    def test_simultaneous_asset_lots_share_remaining_capacity_proportionally(self):
        requests = [
            request("a120", "ALGO", 0, 3, "100", "0.8"),
            request("a240", "ALGO", 0, 5, "100", "0.4"),
            request("wld", "WLD", 0, 4, "120"),
        ]
        snapshots = {0: {"ALGO": D(100), "WLD": D(100)},
                     3: {"ALGO": D(100), "WLD": D(100)},
                     4: {"ALGO": D(100)}}
        allocations, trace = simulate(requests, snapshots)
        ratio = NOMINAL_LIMIT / D(200)
        self.assertAlmostEqual(allocations["a120"], D(80) * ratio * D(2) / D(3))
        self.assertAlmostEqual(allocations["a240"], D(80) * ratio / D(3))
        self.assertAlmostEqual(allocations["wld"], D(120) * ratio)
        self.assertLessEqual(trace[0]["occupied"], NOMINAL_LIMIT)
        self.assertAlmostEqual(trace[0]["occupied"], NOMINAL_LIMIT)
        self.assertEqual(simulate(list(reversed(requests)), snapshots), (allocations, trace))

    def test_overlap_asset_block_partial_release_and_no_top_up(self):
        requests = [
            request("a", "ALGO", 0, 2, "90"),
            request("b", "ALGO", 0, 4, "30"),
            request("blocked", "ALGO", 2, 6, "50"),
            request("w", "WLD", 2, 3, "100"),
            request("released", "ALGO", 4, 6, "100"),
        ]
        snapshots = {0: {"ALGO": D(100)}, 2: {"ALGO": D(100), "WLD": D(100)},
                     3: {"ALGO": D(100)}, 4: {"ALGO": D(100)}}
        allocations, trace = simulate(requests, snapshots)
        self.assertEqual(allocations["a"], D("67.5"))
        self.assertEqual(allocations["b"], D("22.5"))
        self.assertEqual(allocations["blocked"], D(0))
        self.assertEqual(allocations["w"], D(100))
        self.assertEqual(allocations["released"], D(100))
        self.assertEqual(trace[2]["occupied"], D("22.5"))

    def test_open_losses_sum_without_offset_and_lock_until_fully_flat(self):
        requests = [
            request("a", "ALGO", 0, 4, "100"),
            request("w", "WLD", 0, 3, "50", side=-1),
            request("profit", "BTC", 0, 5, "20"),
            request("threshold", "ETH", 1, 2, "5"),
            request("recovery", "ETH", 2, 4, "5"),
            request("still_locked", "ETH", 4, 6, "5"),
            request("flat", "ETH", 5, 6, "5"),
        ]
        snapshots = {
            0: {"ALGO": D(100), "WLD": D(100), "BTC": D(100)},
            1: {"ALGO": D(94), "WLD": D(108), "BTC": D(200)},
            2: {"ALGO": D(100), "WLD": D(100), "BTC": D(200)},
            3: {"ALGO": D(100), "BTC": D(200)},
            4: {"BTC": D(200)}, 5: {"ETH": D(100)},
        }
        allocations, trace = simulate(requests, snapshots)
        self.assertEqual(trace[1]["loss_by_asset"], {"ALGO": D(6), "WLD": D(4), "BTC": D(0)})
        self.assertEqual(trace[1]["open_loss"], D(10))
        self.assertTrue(trace[1]["warning"])
        self.assertTrue(trace[1]["blocked_by_loss"])
        self.assertEqual(allocations["threshold"], D(0))
        self.assertFalse(trace[2]["warning"])
        self.assertTrue(trace[2]["locked"])
        self.assertEqual(allocations["recovery"], D(0))
        self.assertEqual(allocations["still_locked"], D(0))
        self.assertEqual(allocations["flat"], D(5))
        self.assertFalse(trace[5]["locked"])

    def test_new_positions_marked_and_threshold_latches(self):
        requests = [request("a", "ALGO", 0, 2, "100", price="100"),
                    request("b", "WLD", 1, 3)]
        allocations, trace = simulate(requests, {0: {"ALGO": D(90)},
                                                 1: {"ALGO": D(100)}})
        self.assertTrue(trace[0]["warning"])
        self.assertFalse(trace[0]["blocked_by_loss"])
        self.assertTrue(trace[1]["locked"])
        self.assertEqual(allocations["b"], D(0))

    def test_cost_stress_scales_original_net_and_positive_funding_only(self):
        self.assertEqual(scaled_net(D(100), D(25), D(-20), D(2), D(1), D("0.5")),
                         (D(-5), D("-5.875")))
        self.assertEqual(scaled_net(D(100), D(50), D(10), D(2), D(1), D(-3)),
                         (D(5), D("3.5")))

    def test_missing_prices_and_invalid_inputs_fail_closed(self):
        row = request("a", "ALGO", 0, 2)
        with self.assertRaises(ValueError):
            simulate([row], {})
        with self.assertRaises(ValueError):
            simulate([row], {0: {"ALGO": D(100)}, 1: {}})
        for bad in (dict(row, exit=0), dict(row, factor=D("1.01")),
                    dict(row, nominal=D("NaN")), dict(row, price=D(0))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                simulate([bad], {})
        with self.assertRaises(ValueError):
            simulate([row, row], {})
        with self.assertRaises(ValueError):
            scaled_net(D(100), D(101), D(1), D(1), D(1), D(1))

    def test_zero_and_full_capacity_never_create_positions(self):
        requests = [request("a", "A", 0, 2, "1000"),
                    request("zero", "B", 0, 2, "0"),
                    request("full", "C", 1, 3, "100")]
        allocations, trace = simulate(requests, {0: {"A": D(100)},
                                                 1: {"A": D(100)}})
        self.assertEqual(allocations["zero"], D(0))
        self.assertEqual(allocations["full"], D(0))
        self.assertLessEqual(trace[1]["occupied"], NOMINAL_LIMIT)
        self.assertAlmostEqual(trace[1]["occupied"], NOMINAL_LIMIT)

    def test_rounding_keeps_budget_and_warns_conservatively_at_threshold(self):
        requests = [request("a", "ALGO", 0, 2, "200"),
                    request("b", "WLD", 1, 3, "10")]
        allocations, trace = simulate(requests, {
            0: {"ALGO": D(100)}, 1: {"ALGO": D("94.5")},
        })
        self.assertLessEqual(trace[0]["occupied"], NOMINAL_LIMIT)
        self.assertEqual(trace[1]["open_loss"], D(10))
        self.assertTrue(trace[1]["warning"])
        self.assertEqual(allocations["b"], D(0))

    def test_many_simultaneous_groups_never_exceed_capacity(self):
        requests = [request(str(i), str(i), 0, 1, str(i + 1)) for i in range(50)]
        snapshots = {0: {str(i): D(100) for i in range(50)}}
        allocations, trace = simulate(requests, snapshots)
        self.assertLessEqual(sum(allocations.values()), NOMINAL_LIMIT)
        self.assertLessEqual(trace[0]["occupied"], NOMINAL_LIMIT)


if __name__ == "__main__":
    unittest.main()
