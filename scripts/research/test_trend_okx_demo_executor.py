import copy
import json
import unittest
from decimal import Decimal as D
from unittest.mock import patch

import trend_okx_demo_executor as bot
from okx_demo_preflight import PreflightError, VenueError

KEYS = ("k", "s", "p")
NOW = 1_800_000_000_000 // bot.DAY * bot.DAY + 600_000
IDS = {"BTC": "BTC-USD_UM_XPERP-310404", "ETH": "ETH-USD_UM_XPERP-310404"}


class Exchange:
    """Small in-memory venue: market orders fill at the mark price, 5 bp fee."""

    def __init__(self):
        self.px = {"BTC": D(50000), "ETH": D(1600)}
        self.val = {"BTC": D("0.0001"), "ETH": D("0.001")}
        self.pos, self.orders, self.bills, self.extra = {}, [], [], []
        self.uid, self.perm, self.timeout, self.posts = "2", "read_only,trade", False, 0

    def get(self, path, keys, **q):
        if path.endswith("account/config"):
            return [{"perm": self.perm, "posMode": "net_mode", "uid": self.uid, "mainUid": "1"}]
        if path.endswith("account/instruments"):
            return [{"instId": i, "state": "live", "ctType": "linear", "settleCcy": "USD", "ctValCcy": c,
                     "ctVal": str(self.val[c]), "lotSz": "1", "minSz": "1", "expTime": "1"}
                    for c, i in IDS.items() if q.get("instId", i) == i]
        if path.endswith("mark-price"):
            return [{"markPx": str(self.px[bot.coin_of(q["instId"])])}]
        if path.endswith("account/positions"):
            return [{"instId": i, "pos": str(p), "mgnMode": "cross"} for i, p in self.pos.items()] + self.extra
        if path.endswith("orders-history"):
            return copy.deepcopy(self.orders)
        if path.endswith("orders-history-archive"):
            return []
        if path.endswith("bills-archive"):
            return [b for b in self.bills if int(b["ts"]) >= int(q["begin"])]
        if path == bot.ORDER:
            return [o for o in self.orders if o["clOrdId"] == q["clOrdId"]]
        raise AssertionError(path)

    def request(self, method, path, keys, body="", expires=None):
        self.posts += 1
        b = json.loads(body)
        coin = bot.coin_of(b["instId"])
        size = D(b["sz"])
        new = self.pos.get(b["instId"], D(0)) + (size if b["side"] == "buy" else -size)
        self.pos[b["instId"]] = new
        if not new:
            del self.pos[b["instId"]]
        self.orders.append({**b, "ordId": str(len(self.orders) + 1), "state": "filled", "accFillSz": b["sz"],
                            "avgPx": str(self.px[coin]), "feeCcy": "USD", "uTime": str(NOW + len(self.orders)),
                            "fee": str(-size * self.val[coin] * self.px[coin] * D("0.0005"))})
        if self.timeout:
            raise OSError("timeout")
        return [{"sCode": "0"}]


class TrendTest(unittest.TestCase):
    def setUp(self):
        self.ex, self.state = Exchange(), bot.new_state(NOW)
        self.targets = {"BTC": -1, "ETH": -1}
        for name, value in (("get", self.ex.get), ("request", self.ex.request),
                            ("read_signal", lambda c, n: self.targets[c]), ("now_ms", lambda: NOW)):
            p = patch.object(bot, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = patch.dict("os.environ", OKX_TREND_DEMO_UID="2")
        p.start()
        self.addCleanup(p.stop)
        p = patch.object(bot.time, "sleep", lambda s: None)
        p.start()
        self.addCleanup(p.stop)

    def go(self, mode="live", now=NOW, keys=KEYS):
        report = {"actions": [], "notes": [], "errors": []}
        bot.run(mode, self.state, keys, report, now)
        return report

    def test_entry_is_half_of_each_subaccount_and_repeats_send_nothing(self):
        self.go()
        self.assertEqual(self.ex.pos, {IDS["BTC"]: D(-50), IDS["ETH"]: D(-156)})
        self.go()
        self.assertEqual(self.ex.posts, 2)

    def test_dry_and_watch_send_nothing(self):
        self.assertEqual(len(self.go("dry")["actions"]), 2)
        self.go("watch")
        self.assertEqual((self.ex.posts, self.state["trades"], self.state["stopped"]), (0, [], None))

    def test_dry_without_key_only_reads_signal(self):
        self.assertEqual(self.go("dry", keys=("", "", ""))["signals"], self.targets)
        with self.assertRaises(PreflightError):
            self.go("live", keys=("", "", ""))

    def test_reversal_books_price_fees_and_funding(self):
        self.go()
        self.ex.bills = [{"instId": IDS["BTC"], "billId": "1", "ts": str(NOW + 100), "ccy": "USD", "balChg": "0.5"}]
        self.ex.px["BTC"] = D(40000)
        self.targets["BTC"] = 1
        self.go(now=NOW + bot.DAY)
        trade = self.state["trades"][0]
        # 0,005 BTC * 10.000 = 50; Gebühren 0,125 + 0,1; Funding 0,5
        self.assertEqual(D(trade["net"]), D("50.275"))
        self.assertEqual(self.ex.pos[IDS["BTC"]], D(68))
        self.go("watch", now=NOW + bot.DAY)
        self.assertEqual(self.state["bills"], ["1"])

    def test_neutral_closes_without_new_entry(self):
        self.go()
        self.targets = {"BTC": 0, "ETH": 0}
        self.go(now=NOW + bot.DAY)
        self.assertEqual(self.ex.pos, {})

    def test_timeout_after_acceptance_does_not_duplicate(self):
        self.ex.timeout = True
        self.go()
        self.assertEqual(self.ex.posts, 2)

    def test_lost_state_update_is_recovered_from_history(self):
        old = copy.deepcopy(self.state)
        self.go()
        new = copy.deepcopy(self.state)
        self.state = old
        self.go()
        self.assertEqual(self.ex.posts, 2)
        self.assertEqual(self.state["coins"], new["coins"])

    def test_late_order_history_does_not_halt(self):
        real = self.ex.get
        with patch.object(bot, "get", lambda p, k, **q: [] if "orders-history" in p else real(p, k, **q)):
            self.go()
        self.go()
        self.assertEqual((self.ex.posts, len(self.state["orders"])), (2, 2))

    def test_drawdown_closes_and_stays_stopped(self):
        self.go()
        self.ex.px = {"BTC": D(81000), "ETH": D(2600)}
        self.go("watch")
        self.assertEqual(self.ex.pos, {})
        self.assertEqual(self.state["stopped"]["reason"], "Rückgang 30 %")
        posts = self.ex.posts
        self.go(now=NOW + bot.DAY)
        self.assertEqual(self.ex.posts, posts)

    def test_foreign_position_halts_without_orders(self):
        self.ex.extra = [{"instId": "SOL-USD_UM_XPERP-310404", "pos": "1"}]
        with self.assertRaises(bot.Halt):
            self.go()
        self.assertEqual(self.ex.posts, 0)

    def test_account_guards(self):
        for field, value in (("uid", "1"), ("perm", "read_only,trade,withdraw"), ("perm", "read_only")):
            old = getattr(self.ex, field)
            setattr(self.ex, field, value)
            with self.assertRaises(PreflightError):
                self.go()
            setattr(self.ex, field, old)
        for uid in ("", "3"):   # fehlt oder anderes Konto, zum Beispiel D2
            for mode in ("live", "kill"):
                with patch.dict("os.environ", OKX_TREND_DEMO_UID=uid), self.assertRaises(PreflightError):
                    self.go(mode)
        self.assertEqual(self.ex.posts, 0)

    def test_kill_closes_and_stops(self):
        self.go()
        self.assertEqual(self.go("kill")["errors"], [])
        self.assertEqual(self.ex.pos, {})
        self.assertEqual(self.state["stopped"]["reason"], "Not-Aus")

    def test_rejected_order_is_an_error(self):
        def reject(*a, **k):
            raise VenueError(200, "POST", bot.ORDER, {"code": "1", "data": [{"sCode": "51008"}]})
        with patch.object(bot, "request", reject):
            self.assertEqual(len(self.go()["errors"]), 2)
        self.assertEqual(self.state["trades"], [])

    def reject_btc(self, method, path, keys, body="", expires=None):
        if "BTC" in body:
            raise VenueError(200, "POST", bot.ORDER, {"code": "1", "data": [{"sCode": "51008"}]})
        return self.ex.request(method, path, keys, body)

    def test_failed_btc_close_does_not_block_eth(self):
        for case in ("stop", "signal"):
            with self.subTest(case):
                self.setUp()
                self.go()
                if case == "stop":
                    self.ex.px = {"BTC": D(81000), "ETH": D(2600)}
                else:
                    self.targets = {"BTC": 0, "ETH": 0}
                with patch.object(bot, "request", self.reject_btc):
                    self.assertEqual(len(self.go(now=NOW + bot.DAY)["errors"]), 1)
                self.assertEqual(list(self.ex.pos), [IDS["BTC"]])


class SignalTest(unittest.TestCase):
    def rows(self, n=61):
        today = NOW // bot.DAY * bot.DAY
        return [[today - (n - 1 - i) * bot.DAY, 0, 0, 0, str(i + 1)] for i in range(n)]

    def test_closed_days_only(self):
        rows = self.rows()
        rows[-1][4] = "0.01"
        self.assertEqual(bot.signal(bot.daily_closes(rows, NOW)), 1)

    def test_gap_or_stale_data_is_refused(self):
        for rows in (self.rows()[:30] + self.rows()[31:], self.rows()[:-2]):
            with self.assertRaises(PreflightError):
                bot.daily_closes(rows, NOW)

    def test_down_and_neutral(self):
        up = [D(i) for i in range(1, 61)]
        self.assertEqual(bot.signal(up[::-1]), -1)
        self.assertEqual(bot.signal([D(5)] * 60), 0)


if __name__ == "__main__":
    unittest.main()
