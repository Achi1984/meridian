import unittest
from decimal import Decimal as D
from unittest.mock import Mock, patch
import okx_filter_demo as bot
from okx_short_filter import decide


class FilterDemoTests(unittest.TestCase):
    def test_mirrored_veto(self):
        now = 7200000
        oi = [(now, "11"), (now-3600000, "10")]
        for side, rate, accepted in [("LONG", ".01", False), ("SHORT", ".01", True),
                                     ("SHORT", "-.01", False), ("LONG", "-.01", True)]:
            funding = dict(instId="BTC", ts=now, fundingRate=rate)
            self.assertEqual(decide(side, funding, oi, now, "BTC")["filtered"+side.title()], accepted)

    def test_paired_demo(self):
        for side, accepted in [("LONG", True), ("SHORT", True), ("SHORT", False), ("LONG", False)]:
            with self.subTest(side=side, accepted=accepted):
                self.simulate(side, accepted)

    def simulate(self, side, accepted):
        journal = Mock(data={"sessions": {}})
        signal = dict(status="EVALUATED", lastSessionUtc="2026-11-27", flatStartSignal=side,
                      filteredLong=side=="LONG" and accepted, filteredShort=side=="SHORT" and accepted)
        day = "2026-11-26"
        entry_id = "MerF20261126I"
        journal.data["sessions"][day] = dict(day=day, signal=side, accepted=accepted,
            modelEntry="60000", openedMs=0, demoFilled=False, state="reserved" if accepted else "tracking")
        orders = {}
        def send(keys, cid, direction, closing, price=None):
            orders[cid] = dict(ordId=cid, feeCcy="USDC", fee="-0.003", avgPx="60000",
                               pnl="0", accFillSz=str(bot.SIZE), side=direction, closing=closing)
        if accepted:
            send((), entry_id, "buy" if side=="LONG" else "sell", False)
        book = dict(ts=1000000, bids=[["59999","1"]], asks=[["60000","1"]])
        with (patch.object(bot, "observation", return_value=signal),
              patch.object(bot, "quote", return_value=(book, D(59999), D(60000))),
              patch.object(bot, "send", side_effect=send),
              patch.object(bot, "read_order", side_effect=lambda k,c,*_: orders.get(c)),
              patch.object(bot, "get", side_effect=lambda path,*a,**kw: [] if "pending" in path else [{"ordId":entry_id}]),
              patch.object(bot, "verify_position"), patch.object(bot, "datetime") as clock):
            clock.now.return_value.date.return_value.isoformat.return_value="2026-11-28"
            bot.run((), journal)
            bot.run((), journal)
        self.assertEqual(list(journal.data["sessions"]), [day])
        trade=journal.data["sessions"][day]
        self.assertEqual(trade["state"], "closed")
        self.assertEqual(len(orders), 2 if accepted else 0)
        self.assertEqual(trade["modelFiltered"], trade["modelBase"] if accepted else "0")
        if accepted:
            self.assertEqual(orders[entry_id]["side"], "buy" if side=="LONG" else "sell")
            self.assertTrue(orders["MerF20261126O"]["closing"])
            self.assertEqual(D(trade["demoAfterFees"]), D("-.006"))


class FundingTest(unittest.TestCase):
    def test_complete_and_incomplete_intervals(self):
        trade = dict(openedMs=60000, entryOrder="open", exitOrder="close")
        def bill(i, kind, order="", change="0"):
            return dict(instId=bot.INSTRUMENT, ccy="USDC", billId=str(i), type=kind,
                        ordId=order, balChg=change)
        opening, closing = bill(1, "2", "open"), bill(5, "2", "close")
        for pages, expected in [
            ([[closing], [opening]], D(0)),
            ([[closing, bill(4,"8",change="-.02")], [bill(2,"8",change=".01"), opening]], D("-.01")),
            ([[closing], []], None), ([[opening]], None),
            ([[closing, bill(3, "2", "other"), opening]], None),
            ([[closing], [closing, opening]], None),
        ]:
            with self.subTest(pages=pages), patch.object(bot, "get", side_effect=pages):
                self.assertEqual(bot.funding_between_orders((), trade), expected)
