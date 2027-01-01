import json
import unittest

from engine import fill
from sentinel import Sentinel, scout, veto
from test_engine import batch, event


def market(ts, direction=1, shift=0.4, volume=100, imbalance=True, pair=False):
    group = batch(ts)
    for i in range(2 if pair else 1):
        book = event(ts, price=100 + shift * direction, s=group[i]["symbol"],
                     side=direction if imbalance else 0)
        book["buy" if direction == 1 else "sell"] = volume
        group[i] = book
    return group


def warm():
    s = Sentinel()
    for ts in range(1, 301):
        s.observe(batch(ts))
    return s


class SentinelTests(unittest.TestCase):
    def test_symmetric_fill_and_after_costs(self):
        for d in (-1, 1):
            s = warm()
            self.assertEqual(s.summary()["state"], "Vorlauf")
            s.observe(market(301, d))
            before = s.summary()
            self.assertEqual(before["approved"], 1)
            self.assertIsNone(before["open"])
            self.assertEqual(before["recent"][0]["score"], 100)
            entry = market(302, d, 0.41)
            s.observe(entry)
            self.assertEqual(s.summary()["state"], "Offen")
            self.assertLess(s.summary()["equity"], 1000)
            qty = s.bot.pos["qty"]
            bought = fill(entry[0], d, qty)
            self.assertEqual(s.bot.pos["entry"], bought[0])
            s.observe(market(303, d, 1.4))
            self.assertEqual(s.summary()["trades"], 0)
            close = market(304, d, 1.3)
            sold = fill(close[0], -d, qty)
            s.observe(close)
            expected = d * (sold[0] - bought[0]) * qty - bought[1] - sold[1]
            self.assertEqual(s.summary()["net"], round(expected, 4))
            self.assertEqual(s.summary()["wins"], 1)
            json.dumps(s.summary(), allow_nan=False)

    def test_high_score_cannot_override_costs_or_pause(self):
        s = warm()
        s.observe(market(301, shift=0.22))
        r = s.summary()
        self.assertEqual(r["recent"][0]["score"], 100)
        self.assertEqual(r["recent"][0]["reason"], "Kosten")
        self.assertEqual(r["vetoes"], 1)
        self.assertIsNone(s.bot.pending)
        s.bot.paused = True
        self.assertEqual(veto(s.history["BTC"], 1, s.bot), "Tageslimit")
        s.observe(market(302, shift=0.22))
        s.observe(market(303, shift=1.5))
        s.observe(market(304, shift=1.5))
        r = s.summary()
        self.assertEqual(r["net"], 0)
        self.assertEqual(r["shadow"]["wins"], 1)
        self.assertGreater(r["shadow"]["net"], 0)

    def test_low_score_observation_and_cooldown(self):
        s = warm()
        s.observe(market(301, volume=14, imbalance=False))
        r = s.summary()
        self.assertEqual(r["recent"][0]["decision"], "Beobachten")
        self.assertEqual((r["vetoes"], r["approved"], r["rejected"]), (0, 0, 1))
        for ts in range(302, 311):
            s.observe(market(ts, shift=0.45))
        self.assertEqual(s.summary()["signals"], 1)

    def test_portfolio_one_slot_and_gap(self):
        s = warm()
        s.observe(market(301, pair=True))
        before = s.summary()
        self.assertEqual((before["signals"], before["approved"], before["vetoes"]),
                         (2, 1, 1))
        s.observe(market(302, pair=True))
        s.observe(market(307, pair=True))
        r = s.summary()
        self.assertEqual((r["gaps"], r["window"], r["trades"]), (1, 1, 1))
        self.assertEqual(r["shadow"]["skipped"], 1)
        self.assertEqual(r["state"], "Vorlauf")
        self.assertEqual(s.bot.model.n, 0)
        self.assertLess(r["net"], 0)

    def test_cancel_on_gap_and_recheck_on_execution(self):
        for cause in ("Datenlücke", "Spread", "Funding", "Buchtiefe"):
            s = warm()
            s.observe(market(301))
            group = market(304 if cause == "Datenlücke" else 302)
            if cause == "Spread":
                for level in group[0]["asks"]:
                    level[0] += 0.02
            if cause == "Funding":
                group[0]["funding_ts"] = 350
            if cause == "Buchtiefe":
                for level in group[0]["asks"]:
                    level[1] = 0.0001
            s.observe(group)
            r = s.summary()
            self.assertEqual(r["recent"][0]["reason"], cause)
            self.assertEqual((r["signals"], r["approved"], r["vetoes"]), (1, 0, 1))
            self.assertEqual(r["shadow"]["skipped"], 1)
            self.assertIsNone(r["open"])

    def test_thin_exit_waits_for_executable_book(self):
        s = warm()
        s.observe(market(301))
        s.observe(market(302))
        thin = market(303)
        for level in thin[0]["bids"]:
            level[1] = 0.0001
        s.observe(thin)
        self.assertEqual(s.summary()["state"], "Datenstopp")
        self.assertEqual(s.summary()["trades"], 0)
        s.observe(market(304))
        self.assertEqual(s.summary()["trades"], 1)
        self.assertEqual(s.summary()["state"], "Vorlauf")
        self.assertEqual(s.bot.model.n, 0)

    def test_boundary_and_bad_ticks_fail_closed(self):
        s = warm()
        s.observe(market(301))
        s.observe(market(302))
        after = market(86401)
        for e in after:
            e["funding_ts"] = 172800
        with self.assertLogs(level="ERROR"):
            s.observe(after)
        self.assertEqual(s.summary()["state"], "Datenstopp")
        self.assertEqual(s.summary()["trades"], 0)
        self.assertIsNone(scout([]))
        for bad in (batch(300), batch(302)[:2]):
            s = warm()
            with self.assertLogs(level="ERROR"):
                s.observe(bad)
            self.assertEqual(s.summary()["state"], "Datenstopp")
            self.assertEqual(s.summary()["asof"], 300)
