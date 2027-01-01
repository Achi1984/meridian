import unittest

from reference import Bar, Trade, common_shock, evaluate, simultaneous_losses, wld_quantity


def trade(name, asset="ALGO", side=1, start=0, exit_minute=2,
          exit_kind="open", entry_fill=100, quantity=1, net=0, exit_price=100,
          touch_direction=0):
    return Trade(name, asset, side, start, exit_minute, exit_kind,
                 entry_fill, quantity, net, exit_price, touch_direction)


class ReferenceTests(unittest.TestCase):
    def test_synchronous_losses_not_sum_of_separate_lows(self):
        bars = {
            ("A", 0): Bar(100, 100, 90, 90),
            ("A", 1): Bar(90, 100, 90, 100),
            ("A", 2): Bar(100, 100, 100, 100),
            ("A", 3): Bar(100, 100, 100, 100),
            ("B", 0): Bar(100, 100, 100, 100),
            ("B", 1): Bar(100, 100, 90, 90),
            ("B", 2): Bar(90, 100, 90, 100),
            ("B", 3): Bar(100, 100, 100, 100),
        }
        result = evaluate([trade("a", "A", exit_minute=3),
                           trade("b", "B", exit_minute=3)], bars)
        self.assertEqual([s["equity"] for s in result["snapshots"]], [0, -10, -10, 0])
        self.assertEqual(result["max_drawdown"], 10)
        self.assertEqual(result["extremes"]["a"]["guaranteed"], -10)
        self.assertEqual(result["extremes"]["b"]["guaranteed"], -10)

    def test_equal_time_exit_and_entry_net_is_booked_once(self):
        bars = {("ALGO", 0): Bar(100, 100, 90, 90),
                ("ALGO", 1): Bar(90, 100, 90, 100),
                ("ALGO", 2): Bar(100, 100, 100, 100)}
        trades = [trade("first", exit_minute=1, exit_price=90, net=-12),
                  trade("second", start=1, entry_fill=90, net=8)]
        snapshots = evaluate(trades, bars)["snapshots"]
        self.assertEqual([(s["minute"], s["equity"]) for s in snapshots],
                         [(0, 0), (1, -12), (2, -4)])
        self.assertEqual(snapshots[1]["open"], {"second": 0})

    def test_drawdown_starts_at_zero_and_recovers(self):
        bars = {("ALGO", 0): Bar(100, 105, 95, 105),
                ("ALGO", 1): Bar(105, 105, 90, 90),
                ("ALGO", 2): Bar(90, 90, 90, 90)}
        result = evaluate([trade("x", exit_price=90, net=-11)], bars)
        self.assertEqual([s["equity"] for s in result["snapshots"]], [0, 5, -11])
        self.assertEqual(result["max_drawdown"], 16)
        loss = evaluate([trade("x", exit_minute=0, exit_price=100, net=-3)], bars)
        self.assertEqual(loss["max_drawdown"], 3)

    def test_short_entry_fill_and_wld_mid_quantity(self):
        bars = {("WLD", 0): Bar(10, 11, 9, 11),
                ("WLD", 1): Bar(11, 11, 11, 11)}
        t = trade("w", "WLD", side=-1, exit_minute=1, entry_fill=9.995,
                  quantity=wld_quantity(10), exit_price=11, net=-12)
        result = evaluate([t], bars)
        self.assertAlmostEqual(result["snapshots"][1]["equity"], -12)
        self.assertAlmostEqual(result["extremes"]["w"]["guaranteed"], -10.05)

    def test_touch_excludes_terminal_close_and_bounds_adverse_extreme(self):
        bars = {("WLD", 0): Bar(100, 101, 99, 100),
                ("WLD", 1): Bar(100, 110, 80, 85)}
        t = trade("w", "WLD", exit_minute=1, exit_kind="touch",
                  exit_price=105, net=4, touch_direction=1)
        result = evaluate([t], bars)
        self.assertEqual([s["equity"] for s in result["snapshots"]], [0, 0, 4])
        self.assertEqual(result["extremes"]["w"],
                         {"guaranteed": -1, "possible": -20, "ambiguous": True})

    def test_no_touch_after_exit_and_fail_on_missing_minute(self):
        bars = {("ALGO", 0): Bar(100, 101, 99, 100),
                ("ALGO", 2): Bar(100, 100, 100, 100)}
        with self.assertRaisesRegex(ValueError, "missing minute"):
            evaluate([trade("x")], bars)
        bars[("ALGO", 1)] = Bar(100, 105, 99, 104)
        t = trade("x", exit_minute=1, exit_kind="touch", exit_price=105, touch_direction=1)
        self.assertEqual(evaluate([t], bars)["snapshots"][-1]["minute"], 2)
        with self.assertRaisesRegex(ValueError, "before terminal"):
            evaluate([trade("x", exit_minute=2, exit_kind="touch", exit_price=100,
                            touch_direction=1)], bars)

    def test_touch_open_and_gap_through(self):
        bars = {("ALGO", 0): Bar(100, 101, 99, 100),
                ("ALGO", 1): Bar(95, 98, 90, 92)}
        t = trade("x", exit_minute=1, exit_kind="touch", exit_price=95,
                  touch_direction=-1, net=-6)
        result = evaluate([t], bars)
        self.assertEqual(result["snapshots"][-1]["minute"], 1)
        self.assertEqual(result["extremes"]["x"]["guaranteed"], -5)
        self.assertFalse(result["extremes"]["x"]["ambiguous"])
        bars[("ALGO", 1)] = Bar(94, 98, 90, 92)
        with self.assertRaisesRegex(ValueError, "unresolved gap-through"):
            evaluate([t], bars)

    def test_post_exit_bars_are_not_used(self):
        bars = {("ALGO", 0): Bar(100, 105, 99, 104),
                ("ALGO", 1): Bar(1, 0, 0, 0)}
        t = trade("x", exit_minute=0, exit_kind="touch", exit_price=105,
                  touch_direction=1, net=4)
        self.assertEqual(evaluate([t], bars)["snapshots"][-1]["equity"], 4)

    def test_time_exit_must_match_open_or_close(self):
        bars = {("ALGO", 0): Bar(100, 103, 99, 102)}
        result = evaluate([trade("x", exit_minute=0, exit_kind="close",
                                 exit_price=102, net=1)], bars)
        self.assertEqual(result["snapshots"][-1]["equity"], 1)
        with self.assertRaisesRegex(ValueError, "does not match"):
            evaluate([trade("x", exit_minute=0, exit_kind="close", exit_price=100)], bars)

    def test_common_asset_shock_has_no_diversification_bonus(self):
        trades = [trade("120", quantity=10), trade("240", quantity=10)]
        result = common_shock(trades, {"ALGO": -.05})
        self.assertEqual(result["positions"], {"120": -50, "240": -50})
        self.assertEqual(result["total"], -100)
        mixed = common_shock([trades[0], trade("short", side=-1, quantity=10)],
                             {"ALGO": -.05})
        self.assertEqual(mixed["positions"], {"120": -50, "short": 50})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            common_shock([trades[0], trades[0]], {"ALGO": -.05})

    def test_simultaneous_losses_share_one_asset_path(self):
        bars = {("ALGO", 0): Bar(100, 100, 95, 95),
                ("ALGO", 1): Bar(95, 100, 95, 100),
                ("ALGO", 2): Bar(100, 100, 100, 100)}
        trades = [trade("120"), trade("240", quantity=2)]
        result = evaluate(trades, bars)
        simultaneous = simultaneous_losses(result, ["120", "240"])
        self.assertEqual([(s["minute"], s["open"]) for s in simultaneous],
                         [(1, {"120": -5, "240": -10})])

    def test_invalid_bars_and_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "OHLC"):
            evaluate([trade("x", exit_minute=0)],
                     {("ALGO", 0): Bar(100, 90, 99, 100)})
        with self.assertRaises(ValueError):
            wld_quantity(float("nan"))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            evaluate([trade("x"), trade("x")], {})


if __name__ == "__main__":
    unittest.main()
