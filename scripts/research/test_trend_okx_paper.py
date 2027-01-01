import copy
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import trend_okx_paper as bot

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "research" / "okx-xperp-v1"))
import step3  # noqa: E402

B, BAR, DAY = bot.BEGIN, bot.BAR, bot.DAY


def market(days, seed=1, vol=.002, drift=0.):
    """Random candles per coin plus 60 days of spot closes and 8h funding."""
    rnd, bars, rates, spot = random.Random(seed), {}, {}, {}
    for coin in bot.CONTRACTS:
        p, bars[coin] = 100., {}
        for t in range(B, B + days * DAY, BAR):
            o, c = p, p * (1 + drift + rnd.gauss(0, vol))
            bars[coin][t], p = (o, max(o, c) * 1.0005, min(o, c) * .9995, c), c
        rates[coin] = {t: rnd.uniform(-1e-4, 2e-4) for t in range(B, B + days * DAY, bot.FUNDING)}
        q, spot[coin] = 100., {}
        for i in range(-60, days + 1):
            q *= 1 + rnd.gauss(0, .03)
            spot[coin][B + i * DAY] = q
    return bars, rates, spot


def reader(spot):
    return lambda coin, day: bot.signal([spot[coin][day - (60 - i) * DAY] for i in range(60)])


class PaperTest(unittest.TestCase):
    def test_matches_the_reviewed_step3_simulation(self):
        days = 40
        bars, rates, spot = market(days)
        state = bot.new_state()
        bot.advance(state, bars, rates, B + days * DAY, reader(spot))
        for name, cost in bot.COSTS.items():
            book = state["books"][name]
            self.assertIsNone(book["stoppedAt"])
            runs = {c: step3.simulate(spot[c], bars[c], rates[c], B, B + days * DAY, cost) for c in bars}
            self.assertGreater(len(book["trades"]), 4)
            self.assertAlmostEqual(bot.equity(book, state["marks"]), sum(r["final"] for r in runs.values()), 6)
            for c, r in runs.items():
                mine = [(x["side"], x["entryAt"], x.get("exitAt")) for x in book["trades"] if x["coin"] == c]
                self.assertEqual(mine, [(x["side"], x["entryAt"], x.get("exitAt")) for x in r["trades"]])
                self.assertAlmostEqual(book["coins"][c]["funding"], r["funding"], 8)
            path = [(sum(x[0] for x in p), sum(x[1] for x in p))
                    for p in zip(*(r["path"][:-1] for r in runs.values()))]
            self.assertAlmostEqual(book["maxDrawdown"], step3.drawdown(path, 1000.), 9)

    def test_split_runs_equal_one_run(self):
        bars, rates, spot = market(12, 3)
        one, many = bot.new_state(), bot.new_state()
        bot.advance(one, bars, rates, B + 12 * DAY, reader(spot))
        rnd, t = random.Random(5), B
        while t < B + 12 * DAY:
            t = min(t + rnd.randint(1, 400) * BAR, B + 12 * DAY)
            bot.advance(many, bars, rates, t, reader(spot))
            many = json.loads(json.dumps(many))
        self.assertEqual(json.loads(json.dumps(one)), many)

    def test_drawdown_closes_at_next_open_and_never_reenters(self):
        bars, rates, _ = market(4, 2, 0., .0015)
        state = bot.new_state()
        bot.advance(state, bars, rates, B + 4 * DAY, lambda c, d: -1)
        book = state["books"]["basis"]
        self.assertEqual({x["reason"] for x in book["trades"]}, {"Verlustgrenze"})
        self.assertEqual(len(book["trades"]), 2)
        self.assertEqual(book["trades"][0]["exitAt"], book["stoppedAt"])
        self.assertGreaterEqual(book["maxDrawdown"], .30)
        self.assertFalse(any(c["qty"] for c in book["coins"].values()))

    def test_failed_signal_keeps_cursor_before_the_decision(self):
        bars, rates, _ = market(1)
        state = bot.new_state()

        def fail(coin, day):
            raise ValueError("gap")
        with self.assertRaises(ValueError):
            bot.advance(state, bars, rates, B + DAY, fail)
        self.assertEqual(state["cursor"], B + 2 * BAR)
        self.assertEqual(state["signals"], {})
        bot.advance(state, bars, rates, B + DAY, lambda c, d: 1)
        self.assertEqual(state["books"]["basis"]["trades"][0]["entryAt"], B + 2 * BAR)

    def test_pending_stops_do_not_need_a_signal(self):
        bars, rates, _ = market(2, 2, 0.)
        state = bot.new_state()
        bot.advance(state, bars, rates, B + DAY + 2 * BAR, lambda c, d: -1)

        def fail(coin, day):
            raise ValueError("gap")
        one = copy.deepcopy(state)
        for book in state["books"].values():
            book["halt"] = True
        bot.advance(state, bars, rates, B + 2 * DAY, fail)
        for book in state["books"].values():
            self.assertEqual(book["stoppedAt"], B + DAY + 2 * BAR)
        one["books"]["stress"]["halt"] = True       # nur ein Buch: Nachholen zum selben Kurs
        with self.assertRaises(ValueError):
            bot.advance(one, bars, rates, B + 2 * DAY, fail)
        bot.advance(one, bars, rates, B + 2 * DAY, lambda c, d: -1)
        self.assertEqual(one["books"]["stress"], state["books"]["stress"])
        self.assertIsNone(one["books"]["basis"]["stoppedAt"])

    def test_new_ledger_only_until_the_end_of_the_start_day(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(bot, "fetch", side_effect=AssertionError), \
                patch("builtins.print"):
            out = Path(folder) / "state.json"
            with patch.object(bot.time, "time", lambda: (B + DAY) / 1000), self.assertRaises(SystemExit):
                bot.main("new", str(out))
            self.assertFalse(out.exists())
            with patch.object(bot.time, "time", lambda: (B - DAY) / 1000):
                bot.main("new", str(out))
            self.assertTrue(out.exists())

    def test_before_start_nothing_is_read(self):
        with patch.object(bot, "fetch", side_effect=AssertionError):
            state = bot.run(bot.new_state(), B - 1)
        self.assertEqual((state["cursor"], state["error"], state["stale"]), (B, None, False))


class ReaderTest(unittest.TestCase):
    def rows(self, times, confirm="1"):
        return [[str(t), "10", "11", "9", "10", "0", "0", "0", confirm] for t in sorted(times, reverse=True)]

    def test_bars_stop_at_gap_and_open_candle(self):
        times = [B + i * BAR for i in range(10)]
        with patch.object(bot, "okx", lambda p: self.rows(times[:4] + times[5:])):
            self.assertEqual(bot.read_bars("BTC", B, B + 20 * BAR)[1], B + 4 * BAR)
        rows = self.rows(times[9:], "0") + self.rows(times[:9])
        with patch.object(bot, "okx", lambda p: rows):
            self.assertEqual(bot.read_bars("BTC", B, B + 20 * BAR)[1], B + 9 * BAR)

    def test_funding_limits_progress(self):
        def rows(times):
            return [{"fundingTime": str(t), "realizedRate": "0.0001"} for t in times]
        f = bot.FUNDING
        with patch.object(bot, "okx", lambda p: rows([B + f, B, B - f])):
            self.assertEqual(bot.read_funding("BTC", B)[1], B + 2 * f)
        with patch.object(bot, "okx", lambda p: rows([B + 2 * f, B, B - f])):
            self.assertEqual(bot.read_funding("BTC", B)[1], B + f)
        with patch.object(bot, "okx", lambda p: rows([B + f])), self.assertRaises(ValueError):
            bot.read_funding("BTC", B)

    def test_signal_needs_exact_closed_days(self):
        rows = [[B - (60 - i) * DAY, 0, 0, 0, str(i + 1)] for i in range(60)]
        with patch.object(bot, "fetch", lambda u: rows):
            self.assertEqual(bot.read_signal("BTC", B), 1)
        bad = copy.deepcopy(rows)
        bad[-1][0] = B
        for r in (bad, rows[1:]):
            with patch.object(bot, "fetch", lambda u: r), self.assertRaises(ValueError):
                bot.read_signal("BTC", B)


if __name__ == "__main__":
    unittest.main()
