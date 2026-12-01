import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import btc_grid_paper as grid
import btc_grid_window as study


def fixture(evaluation_bars=study.TRAIN_BARS):
    return {
        "instrument": "BTC-USDT", "market": "spot", "bar": "15m",
        "rows": [
            {"timestamp": stamp, "open": 100, "high": 100, "low": 100,
             "close": 100, "closed": True}
            for stamp in range(study.TRAIN_START, study.START + evaluation_bars * grid.BAR, grid.BAR)
        ],
    }


class FrozenGridTests(unittest.TestCase):
    def test_pinned_window_and_identical_inventory_no_trade_parity(self):
        report = study.evaluate(fixture(), study.END)
        self.assertEqual(study.START, 1796169600000)
        self.assertEqual(study.END, 1796774400000)
        self.assertEqual(report["phase"], "final")
        self.assertEqual(report["barsCovered"], 672)
        self.assertEqual(report["valuationAt"], study.END)
        self.assertEqual(report["trainingBars"], 672)
        self.assertEqual(report["modelEvidence"], "zero_fills")
        for initial in report["initialInventory"].values():
            self.assertEqual(initial, {"cash": 500, "btc": 5})
        for arm in report["arms"].values():
            self.assertEqual(arm, report["arms"]["hold"])
            self.assertEqual(arm["markToMarket"]["equity"], 1000)
            self.assertAlmostEqual(arm["hypotheticalLiquidation"]["equity"], 999.35015)
            for basis in ("markToMarket", "hypotheticalLiquidation"):
                self.assertEqual(arm[basis]["vsHold"], 0)
                self.assertEqual(arm[basis]["excessReturnFraction"], 0)
                self.assertEqual(arm[basis]["relativeReturnFraction"], 0)

    def test_liquidation_costs_have_correct_sign_and_do_not_charge_cash(self):
        for cash, btc in ((1000, 0), (500, 5), (0, 10)):
            with self.subTest(cash=cash):
                result = study.valuation(cash, btc, 100)
                exit_value = result["hypotheticalLiquidation"]
                self.assertAlmostEqual(exit_value["exitImpact"], btc * 100 * grid.SLIP)
                self.assertAlmostEqual(exit_value["exitFee"], btc * 100 * (1 - grid.SLIP) * grid.FEE)
                self.assertAlmostEqual(exit_value["equity"],
                                       result["markToMarket"]["equity"] - exit_value["exitImpact"] - exit_value["exitFee"])
                self.assertLessEqual(exit_value["equity"], result["markToMarket"]["equity"])
                self.assertEqual(result["cash"], cash)
                self.assertEqual(result["btc"], btc)
        self.assertEqual(study.valuation(1000, 0, 100)["hypotheticalLiquidation"]["equity"], 1000)

    def test_reuses_simulator_without_mutating_default_report_or_balances(self):
        document = fixture(3)
        for row in document["rows"][study.TRAIN_BARS:]:
            row.update(high=110, low=90)
        bars = study.validated_bars(document, study.START + 3 * grid.BAR)
        legacy = grid.simulate(bars)
        detailed = grid.simulate(bars, include_accounts=True)
        states = detailed.pop("accountStates")
        self.assertEqual(legacy, detailed)
        report = study.evaluate(document, study.START + 3 * grid.BAR)
        self.assertEqual(report["initialInventory"]["fixed"], report["initialInventory"]["hold"])
        self.assertGreater(report["arms"]["fixed"]["fills"], 0)
        self.assertGreater(report["arms"]["fixed"]["cycles"], 0)
        for name, state in states.items():
            arm = report["arms"][name]
            self.assertEqual(arm["cash"], state["cash"])
            self.assertEqual(arm["btc"], state["btc"])
            self.assertEqual(arm["fees"], state["fees"])
            self.assertEqual(arm["markToMarket"]["equity"], state["equity"])
            for basis in ("markToMarket", "hypotheticalLiquidation"):
                result = arm[basis]
                hold = report["arms"]["hold"][basis]
                self.assertAlmostEqual(result["vsHold"], result["equity"] - hold["equity"])
                self.assertAlmostEqual(result["excessReturnFraction"],
                                       result["returnFraction"] - hold["returnFraction"])
                self.assertAlmostEqual(result["relativeReturnFraction"], result["equity"] / hold["equity"] - 1)

    def test_future_bars_cannot_enter_training_or_first_quote_window(self):
        document = fixture(2)
        for i, row in enumerate(document["rows"][:study.TRAIN_BARS]):
            row.update(high=101 if i % 10 == 0 else 100.4,
                       low=99 if i % 10 == 0 else 99.6)
        for row in document["rows"][study.TRAIN_BARS:]:
            row.update(open=200, high=210, low=190, close=200)
        training_targets, training_windows, first_windows = [], [], []
        original_settle, original_quotes = grid.settle, grid.quotes

        def settle(account, orders, bar, *args):
            if "cycles" not in account:
                training_targets.append(bar)
            return original_settle(account, orders, bar, *args)

        def quotes(window, account, *args):
            if "cycles" not in account:
                training_windows.append(window)
            elif len(first_windows) < 3:
                first_windows.append(window)
            return original_quotes(window, account, *args)

        with patch.object(grid, "settle", side_effect=settle), patch.object(grid, "quotes", side_effect=quotes):
            report = study.evaluate(document, study.START + 2 * grid.BAR)
        self.assertEqual(len(training_targets), study.TRAIN_BARS - 16)
        self.assertEqual(training_targets, [
            tuple(row[key] for key in ("open", "high", "low", "close"))
            for row in document["rows"][16:study.TRAIN_BARS]
        ])
        self.assertGreater(report["trainingFills"], 0)
        self.assertTrue(all(bar[3] == 100 for window in training_windows + first_windows for bar in window))
        self.assertEqual(report["anchorPrice"], 100)
        self.assertEqual(report["initialInventory"]["model"]["btc"], 5)
        self.assertEqual(report["arms"]["hold"]["markToMarket"]["equity"], 1500)
        changed = copy.deepcopy(document)
        for row in changed["rows"][study.TRAIN_BARS:]:
            row.update(open=50, high=60, low=40, close=50)
        other = study.evaluate(changed, study.START + 2 * grid.BAR)
        self.assertEqual(report["trainingFills"], other["trainingFills"])
        self.assertEqual(report["initialInventory"], other["initialInventory"])

    def test_nonzero_model_fills_are_distinguished_from_zero_sample(self):
        document = fixture()
        for i, row in enumerate(document["rows"]):
            row.update(high=101 if i % 10 == 0 else 100.4,
                       low=99 if i % 10 == 0 else 99.6)
        report = study.evaluate(document, study.END)
        self.assertEqual(report["modelEvidence"], "fills_observed")
        self.assertGreater(report["trainingFills"], 0)
        self.assertGreater(report["arms"]["model"]["fills"], 0)
        self.assertGreater(report["decisions"]["full"], 0)

    def test_collecting_zero_bars_and_end_cap(self):
        boundary = study.evaluate(fixture(0), study.START)
        self.assertEqual(boundary["phase"], "collecting")
        self.assertEqual(boundary["barsCovered"], 0)
        self.assertEqual(boundary["valuationAt"], study.START)
        partial = study.evaluate(fixture(1), study.START + grid.BAR + 123)
        self.assertEqual(partial["phase"], "collecting")
        self.assertEqual(partial["barsCovered"], 1)
        self.assertEqual(partial["valuationAt"], study.START + grid.BAR)
        final = study.evaluate(fixture(), study.END + grid.BAR)
        self.assertEqual(final["phase"], "final")
        self.assertEqual(final["barsCovered"], 672)

    def test_hold_drawdown_includes_initial_equity(self):
        document = fixture(2)
        document["rows"][-2].update(open=100, high=100, low=80, close=80)
        report = study.evaluate(document, study.START + 2 * grid.BAR)
        self.assertEqual(report["arms"]["hold"]["drawdown"], 100)
        self.assertAlmostEqual(report["arms"]["hold"]["drawdownFraction"], .1)

    def test_pre_start_results_rejected(self):
        with self.assertRaisesRegex(ValueError, "before frozen start"):
            study.evaluate(fixture(0), study.START - 1)

    def test_gaps_duplicates_unordered_and_missing_tail_rejected(self):
        source = fixture(2)
        for kind in ("gap", "duplicate", "unordered", "missing_tail"):
            document = copy.deepcopy(source)
            if kind == "gap":
                del document["rows"][20]
            elif kind == "duplicate":
                document["rows"][20] = document["rows"][19]
            elif kind == "unordered":
                document["rows"][19:21] = reversed(document["rows"][19:21])
            else:
                document["rows"].pop()
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "Duplicate|Gap"):
                study.evaluate(document, study.START + 2 * grid.BAR)

    def test_unclosed_and_future_bars_rejected(self):
        document = fixture(1)
        with self.assertRaisesRegex(ValueError, "Unclosed"):
            study.evaluate(document, study.START + grid.BAR - 1)
        document["rows"][-1]["closed"] = False
        with self.assertRaisesRegex(ValueError, "Unclosed"):
            study.evaluate(document, study.START + grid.BAR)

    def test_invalid_input_rejected(self):
        for field, value in (("timestamp", study.START + 1), ("timestamp", True),
                             ("open", 0), ("close", float("nan")), ("low", 101),
                             ("high", float("inf")), ("closed", "true"), ("close", True)):
            document = fixture(1)
            document["rows"][-1][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                study.evaluate(document, study.START + grid.BAR)
        for key, value in (("market", "swap"), ("instrument", "ETH-USDT"), ("bar", "1m")):
            document = fixture(0)
            document[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                study.evaluate(document, study.START)
        for timestamp in (study.TRAIN_START - grid.BAR, study.END):
            document = fixture(1)
            document["rows"][-1]["timestamp"] = timestamp
            with self.assertRaisesRegex(ValueError, "outside frozen"):
                study.evaluate(document, study.END + grid.BAR)

    def test_cli_local_json_and_no_future_as_of(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.json"
            path.write_text(json.dumps(fixture(1)))
            output = io.StringIO()
            with patch("sys.argv", ["btc_grid_window.py", str(path)]), \
                    patch.object(study.time, "time", return_value=(study.START + grid.BAR) / 1000), \
                    contextlib.redirect_stdout(output):
                study.main()
            self.assertEqual(json.loads(output.getvalue())["phase"], "collecting")
            for now, as_of, message in (
                (study.START - 1, None, "before frozen start"),
                (study.START - 1, "2026-12-09T00:00:00Z", "cannot be in the future"),
                (study.END, "2026-12-09T00:00:00", "ending in Z"),
            ):
                argv = ["btc_grid_window.py", str(path)] + (["--as-of", as_of] if as_of else [])
                errors = io.StringIO()
                with patch("sys.argv", argv), patch.object(study.time, "time", return_value=now / 1000), \
                        contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as caught:
                    study.main()
                self.assertEqual(caught.exception.code, 2)
                self.assertIn(message, errors.getvalue())


if __name__ == "__main__":
    unittest.main()
