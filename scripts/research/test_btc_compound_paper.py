import unittest
from unittest.mock import patch
import btc_compound_paper as model


class CompoundTest(unittest.TestCase):
    def test_hourly_giveback_uses_total_net_and_preserves_legacy_pairs(self):
        pair = dict(hourlyGiveback={}, challengerRealizedNet=2., challengerOpenNet=3.)
        model.measure_giveback(pair, 1, 8., True)
        pair.update(challengerOpenNet=0.)
        model.measure_giveback(pair, 2, -1., False)
        result = pair["hourlyGiveback"]
        self.assertEqual(result["control"]["profitGivenBackUSDT"], 8.)
        self.assertEqual(result["challenger"]["profitGivenBackUSDT"], 3.)
        self.assertEqual(result["challenger"]["peakBar"], 1)
        self.assertFalse(result["fundingVerified"])
        legacy = {}
        model.measure_giveback(legacy, 2, 1., True)
        self.assertEqual(legacy, {})

    def test_short_sizing_pairs_use_shared_fills_and_separate_funding_coverage(self):
        def trade(compound, fixed, missing):
            return {"net": {"compound": compound, "fixed": fixed},
                    "funding": {"compound": 0.1, "fixed": 0.08},
                    "unverifiedFundingHours": missing}
        trades = [trade(9, 7, []), trade(-3, -4, [model.HOUR]), trade(2, 4, [])]
        result = model.short_sizing_comparison(trades)
        self.assertEqual(result["allPairs"], {
            "count": 3, "compoundNetUSDT": 8, "fixedNetUSDT": 7, "differenceUSDT": 1,
            "winningCompoundPairs": 2, "largestWinnerCompoundNetUSDT": 9,
            "compoundNetWithoutLargestWinnerUSDT": -1, "fixedNetWithoutLargestWinnerUSDT": 0,
        })
        self.assertEqual(result["verifiedPairs"]["count"], 2)
        self.assertEqual(result["verifiedPairs"]["differenceUSDT"], 0)
        self.assertEqual(result["unverifiedFundingPairs"], 1)
        self.assertEqual(result["unpricedPairs"], 0)
        self.assertEqual(model.short_sizing_comparison(trades), result)

    def test_short_sizing_marks_incomplete_legacy_evidence_and_unpriced_pairs(self):
        rows = [{"net": {"compound": -3, "fixed": -2}},
                {"unverifiedFundingHours": [], "net": {"compound": 0, "fixed": 0}},
                {"funding": {"fixed": 0, "compound": 0}, "unverifiedFundingHours": [],
                 "net": {"compound": 1, "fixed": float("nan")}}]
        result = model.short_sizing_comparison(rows)
        self.assertEqual(result["unverifiedFundingPairs"], 2)
        self.assertEqual(result["unpricedPairs"], 1)
        self.assertEqual(result["allPairs"]["count"], 2)
        self.assertIsNone(result["allPairs"]["largestWinnerCompoundNetUSDT"])
        self.assertEqual(result["verifiedPairs"]["count"], 0)
        self.assertIsNone(result["verifiedPairs"]["differenceUSDT"])
        self.assertIsNone(model.short_sizing_comparison([])["allPairs"]["compoundNetUSDT"])

    def test_forward_boundary(self):
        state = model.cohort(model.HOUR + 1)
        self.assertEqual(state["cursor"], 2*model.HOUR)
        self.assertEqual(state["bots"]["Short"]["fixed"]["balance"],1000)

    def test_mirrored_reclaim_uses_only_closed_bars(self):
        H=model.HOUR
        hist={i*H:(100+i,102+i,99+i,101+i) for i in range(32)}
        hist[30*H]=(131,132,127,128)
        hist[31*H]=(128,135,128,133)
        self.assertEqual(model.setup(hist,32*H,1),(127,"Signal bestätigt"))
        self.assertEqual(model.setup(hist,32*H,-1),(None,"4h-Trend fehlt"))
        mirror={t:(300-o,300-l,300-h,300-c) for t,(o,h,l,c) in hist.items()}
        self.assertEqual(model.setup(mirror,32*H,-1),(173,"Signal bestätigt"))

    def test_wait_reason_matches_the_first_failed_entry_rule(self):
        H=model.HOUR
        hist={i*H:(100+i,102+i,99+i,101+i) for i in range(32)}
        bot=model.cohort(0)["bots"]["Long"]
        hist[32*H]=(133,135,132,134)
        model.step(bot,hist,32*H,1,0)
        self.assertEqual(bot["decision"],{"reason":"Wartet auf Rücksetzer","closeMs":33*H})
        hist[30*H]=(131,134,127,128)
        model.step(bot,hist,32*H,1,0)
        self.assertEqual(bot["decision"]["reason"],"Bestätigung fehlt")
        self.assertIsNone(bot["position"])

    def test_pairs_share_fills_costs_and_gap_but_size_on_realized_balance(self):
        for side,sign in (("Long",1),("Short",-1)):
            bot=model.cohort(0)["bots"][side]
            bot["compound"]["balance"]=1100
            stop=100-sign*5
            with patch.object(model,"setup",return_value=(stop,"Signal bestätigt")), patch.object(model,"trail",return_value=stop):
                model.step(bot,{0:(100,101,99,100)},0,sign,.01,observed_at=7200000)
                self.assertEqual(bot["decision"],{"closeMs":model.HOUR,"reason":"Position eröffnet"})
                pos=bot["position"]
                self.assertEqual(pos["fundingPerBTC"],0)
                self.assertAlmostEqual(pos["qty"]["compound"]/pos["qty"]["fixed"],1.1)
                gap=100-sign*10
                model.step(bot,{1:(gap,gap+1,gap-1,gap)},1,sign,.001,observed_at=10800000)
                trade,=bot["trades"]
                self.assertEqual((trade["entryObservedAt"],trade["exitObservedAt"]),(7200000,10800000))
                self.assertIsNone(bot["position"])
                self.assertEqual(bot["decision"]["reason"],"Am Stop geschlossen")
                self.assertAlmostEqual(trade["exit"],gap*(1-sign*model.SLIP))
                self.assertAlmostEqual(trade["net"]["compound"]/trade["net"]["fixed"],1.1)
                for arm,qty in pos["qty"].items():
                    gross=sign*qty*(trade["exit"]-trade["entry"])
                    self.assertGreater(trade["fees"][arm],0)
                    self.assertAlmostEqual(trade["funding"][arm],-sign*gap*.001*qty)
                    self.assertAlmostEqual(trade["net"][arm],gross-trade["fees"][arm]+trade["funding"][arm])
                self.assertLess(trade["net"]["fixed"],-5)
                self.assertGreater(bot["fixed"]["drawdown"],0)

    def test_protected_long_installs_cost_adjusted_stop_after_close(self):
        arm = model.cohort(0)["bots"]["Long"]
        with patch.object(model, "setup", return_value=(95, "Signal bestätigt")), patch.object(model, "trail", return_value=95):
            model.step(arm, {0:(100,108,97,106)}, 0, 1, 0, protect_gain=True)
            self.assertEqual(arm["compound"]["closed"], 0)
            self.assertGreater(arm["position"]["stop"], 100)
            model.step(arm, {1:(104,105,99,102)}, 1, 1, 0, protect_gain=True)
        self.assertAlmostEqual(arm["compound"]["balance"], 1000)
        self.assertEqual(arm["compound"]["closed"], 1)

    def _short_path(self, candles, rates=None, missing=()):
        bars = {i*model.HOUR: b for i,b in enumerate(candles)}
        control = model.cohort(0)["bots"]["Short"]
        paired = model.new_short_exit_study(0)
        unmodified = model.cohort(0)["bots"]["Short"]
        with patch.object(model, "setup", side_effect=lambda _, t, sign: (
                (105, "entry") if t == 0 else (None, "waiting"))), \
             patch.object(model, "trail", return_value=110):
            for i, t in enumerate(bars):
                observed = t + model.HOUR + 10
                rate = (rates or {}).get(i, 0)
                model.step(unmodified, bars, t, -1, rate, i not in missing, observed)
                opened = model.step(control, bars, t, -1, rate, i not in missing, observed)
                model.compare_short_exit(paired, control, opened, bars, t,
                                         rate, i not in missing, observed)
        self.assertEqual(control, unmodified)
        return paired

    def test_short_partial_then_next_bar_stop_accounts_for_costs_and_actual_exposure(self):
        candles = [(100, 103, 93, 94), (93, 96, 91, 94), (98, 102, 97, 101),
                   (106, 108, 104, 106)]
        study = self._short_path(candles, {1: .001, 2: .002, 3: .003})
        pair, = study["pairs"]
        first, rest = pair["legs"]
        q = pair["qty"]
        self.assertEqual([x["reason"] for x in pair["legs"]], ["partial_next_open", "stop"])
        self.assertEqual(first["bar"], model.HOUR)
        self.assertEqual(first["observedAt"], 2 * model.HOUR + 10)
        self.assertAlmostEqual(first["qty"], q / 2)
        self.assertAlmostEqual(rest["qty"], q / 2)
        self.assertAlmostEqual(first["fill"], 93 * (1 + model.SLIP))
        self.assertAlmostEqual(rest["net"], rest["funding"])  # fee-adjusted breakeven
        self.assertAlmostEqual(first["funding"] + rest["funding"], q*(93*.001 + 98*.002/2))
        self.assertAlmostEqual(pair["control"]["funding"], q*(93*.001 + 98*.002 + 106*.003))
        for leg in pair["legs"]:
            self.assertAlmostEqual(leg["fees"], leg["qty"] * model.FEE * (pair["entry"] + leg["fill"]))
            self.assertAlmostEqual(leg["net"], leg["qty"] * (pair["entry"] - leg["fill"])
                                   - leg["fees"] + leg["funding"])
        self.assertAlmostEqual(study["summary"]["verifiedNetDifference"],
                               first["net"] + rest["net"] - pair["control"]["net"])
        self.assertEqual(study["summary"]["completedPairs"], 1)
        self.assertIsNone(study["active"])

    def test_short_gap_through_new_stop_precedes_partial_and_stop_has_intrabar_priority(self):
        cases = [
            ([(100, 103, 93, 94), (107, 108, 90, 92)], "gap_stop", 107),
            ([(100, 107, 93, 94)], "stop", 105),
        ]
        for candles, reason, raw in cases:
            with self.subTest(reason=reason):
                pair, = self._short_path(candles)["pairs"]
                leg, = pair["legs"]
                self.assertEqual(leg["reason"], reason)
                self.assertAlmostEqual(leg["fill"], raw * (1 + model.SLIP))
                self.assertAlmostEqual(leg["qty"], pair["qty"])
                self.assertAlmostEqual(pair["pairedNetDifference"], 0)

    def test_missing_funding_excludes_pair_from_net_and_wick_alone_cannot_trigger(self):
        study = self._short_path([(100, 103, 88, 98), (106, 107, 104, 106)], missing={1})
        pair, = study["pairs"]
        self.assertIsNone(pair["triggerBar"])
        self.assertIsNone(pair["pairedNetDifference"])
        self.assertFalse(pair["fundingComplete"])
        self.assertEqual(study["summary"]["fundingVerifiedPairs"], 0)

    def test_short_comparison_skips_preexisting_positions_and_legacy_catchup(self):
        study = model.new_short_exit_study(model.HOUR + 1)
        self.assertEqual(study["start"], 2 * model.HOUR)
        model.compare_short_exit(study, {}, {"at": 0}, {}, model.HOUR, 0, True, 0)
        model.compare_short_exit(study, {"position": {"at": 0}}, None, {},
                                 2 * model.HOUR, 0, True, 0)
        self.assertIsNone(study["active"])
        self.assertEqual(study["summary"]["completedPairs"], 0)

    def test_announced_settlement_requires_a_receipt_even_for_zero(self):
        schedule = [[10, 80]]
        self.assertEqual(model.funding_for_hour(40, {}, schedule), (0., True))
        self.assertEqual(model.funding_for_hour(90, {}, schedule), (0., False))
        with self.assertRaisesRegex(ValueError, "receipt missing"):
            model.funding_for_hour(80, {}, schedule)
        self.assertEqual(model.funding_for_hour(80, {80: 0.}, schedule), (0., True))

    def test_publisher_manages_old_longs_and_only_opens_new_shorts(self):
        import io
        import json
        from contextlib import redirect_stdout
        report = model.cohort(0)
        long = report["bots"]["Long"]
        long["position"] = dict(at=-model.HOUR, entry=100, stop=99, qty={"compound":1, "fixed":1},
                                fundingPerBTC=0, unverifiedFundingHours=[])
        report["longStopComparison"] = dict(start=0, arms={
            name: model.cohort(0)["bots"]["Long"] for name in ("control", "protected")})
        bars = {t:(100, 103, 95, 98) for t in (0, model.HOUR)}
        now = 2*model.HOUR
        with (patch.object(model.Path, "exists", return_value=True),
              patch.object(model.Path, "read_text", return_value=json.dumps(report)),
              patch.object(model.time, "time", return_value=now/1000),
              patch.object(model, "series", return_value=bars), patch.object(model, "funding", return_value={}),
              patch.object(model, "read", return_value=[dict(ts=now, fundingTime=8*model.HOUR, instId=model.SYMBOL)]),
              patch.object(model, "setup", return_value=(105, "entry")) as setup,
              patch.object(model, "trail", return_value=105), redirect_stdout(io.StringIO()) as output):
            model.main()
        report = json.loads(output.getvalue())
        old = report["bots"]["Long"]
        self.assertIsNone(old["position"])
        self.assertEqual(len(old["trades"]), 1)
        self.assertEqual(old["decision"]["reason"], "Archiviert – keine neuen Einstiege")
        self.assertEqual(set(report["bots"]["Short"]["position"]["qty"]), {"fixed", "compound"})
        setup.assert_called_once_with(bars, 0, -1)
        for arm in report["longStopComparison"]["arms"].values():
            self.assertIsNone(arm["position"])
            self.assertEqual(arm["decision"]["reason"], old["decision"]["reason"])

    def test_legacy_observation_remains_an_upper_bound_across_refreshes(self):
        import io
        import json
        from contextlib import redirect_stdout
        report = model.cohort(0)
        report.update(cursor=model.HOUR, asOf=model.HOUR+1000)
        report["bots"]["Short"]["position"] = {"at":0}
        for delay in (2,3):
            with patch.object(model.Path,"exists",return_value=True), \
                 patch.object(model.Path,"read_text",return_value=json.dumps(report)), \
                 patch.object(model.time,"time",return_value=model.HOUR/1000+delay), \
                 patch.object(model,"series",return_value={}), \
                 patch.object(model,"read",return_value=[dict(ts=model.HOUR, fundingTime=8*model.HOUR,instId=model.SYMBOL)]), \
                 redirect_stdout(io.StringIO()) as output:
                model.main()
            report=json.loads(output.getvalue())
            self.assertEqual(report["bots"]["Short"]["position"],{"at":0,"entryKnownBy":model.HOUR+1000})
