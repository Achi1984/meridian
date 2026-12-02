import unittest
from decimal import Decimal as D
from unittest.mock import patch

import fib_confirmation_forward as study

BAR = study.BAR


def bar(close, high="103", low="99", price="101"):
    return (close-BAR,D(100),D(high),D(low),D(price))


def quote(close, bid="100", ask="101"):
    return dict(at=close+1000, received=close+1200,bid=bid,ask=ask)


class Comparison(unittest.TestCase):
    def setUp(self):
        self.report = study.new_report(11*BAR+20)
        self.start = self.report["start"]
        self.bars = [bar(self.start)]
        self.setup = dict(side="buy",stop="95")

    def step(self, index, candle=None, book=True, setup=None):
        close = self.start+index*BAR
        if index:
            self.bars.append(candle or bar(close))
        q = quote(close) if book is True else book
        study.advance(self.report,self.bars,setup,q,close+900)
        return self.report["candidates"]

    def test_paired_spread_fees_common_deadline(self):
        c, = self.step(0,setup=self.setup)
        self.step(1,bar(self.start+BAR,"105","99","104"),quote(self.start+BAR,"104","105"))
        self.assertEqual(c["confirmed"]["entry"],"105")
        self.step(2)
        self.step(3)
        self.step(4,book=quote(self.start+4*BAR,"102","103"))
        for arm,entry in (("immediate",101),("confirmed",105)):
            ledger=c[arm]
            self.assertEqual(ledger["reason"],"deadline")
            expected=study.SIZE*(102-entry)-study.SIZE*study.FEE*(entry+102)
            self.assertEqual(D(ledger["netUSD"]),expected)
        summary=self.report["summary"]
        self.assertEqual((summary["paired"],summary["confirmed"]),(1,1))
        self.assertAlmostEqual(summary["differenceUSD"],-.0004-.0000002)

    def test_skipped_rule_zero_vs_missing_confirmation_quote(self):
        for passed,expected in [(False,"skipped"),(True,"unresolved")]:
            self.setUp()
            c,=self.step(0,setup=self.setup)
            self.step(1,bar(self.start+BAR,"105","99","104" if passed else "102"),None)
            self.step(2); self.step(3); self.step(4)
            self.assertEqual(c["confirmed"]["state"],expected)
            self.assertEqual(self.report["summary"]["paired"],int(not passed))
            self.assertEqual(self.report["summary"]["confirmedNetUSD"],None if passed else 0)

    def test_partial_touch_and_gap_unresolved(self):
        c,=self.step(0,setup=self.setup)
        self.step(1,bar(self.start+BAR,low="94"))
        self.assertEqual(c["immediate"]["reason"],"partial_entry_bar_touch")
        self.setUp()
        c,=self.step(0,setup=self.setup)
        self.bars.append(bar(self.start+BAR))
        self.bars.append(bar(self.start+2*BAR,low="94"))
        self.step(3)
        self.assertEqual(c["confirmed"]["reason"],"missed_confirmation")
        self.assertEqual(c["immediate"]["reason"],"exit_quote_unavailable")
        self.assertEqual(self.report["missedBars"],2)

    def test_short_target_and_duplicate(self):
        setup=dict(side="sell",stop="106")
        c,=self.step(0,setup=setup)
        self.step(0,setup=setup)
        self.assertEqual(len(self.report["candidates"]),1)
        self.step(1)
        self.step(2,bar(self.start+2*BAR,low="85"),quote(self.start+2*BAR,"89","90"))
        self.assertEqual(c["immediate"]["reason"],"target")
        self.assertEqual(c["immediate"]["exit"],"90")

    def test_first_run_and_complete(self):
        report=study.new_report(self.start-20)
        study.advance(report,[bar(self.start-BAR)],self.setup,None,self.start-20)
        self.assertEqual(report["summary"]["candidates"],0)
        self.assertIsNone(report["summary"]["differenceUSD"])
        study.advance(report,[bar(report["end"])],self.setup,None,report["end"]+900)
        self.assertEqual(report["status"],"complete")
        self.assertFalse(report["ordersPlaced"])
        self.assertEqual(report["currency"],"USD")

    def test_fresh_quote_is_after_sighting(self):
        close=self.start
        candles=[[str(close-(i+1)*BAR),"100","103","99","101","0","0","0","1"] for i in range(26)]
        contract=dict(instId=study.INSTRUMENT,settleCcy="USD",ctType="linear",ctValCcy="BTC",
                      state="live",instType="FUTURES",ctVal="1",minSz=".0001",lotSz=".0001",tickSz="0.1")
        for delta,ok in ((999,False),(1001,True),(1400,False)):
            book={"ts":str(close+delta),"bids":[["100","5"]],"asks":[["101","4"]]}
            with patch.object(study,"read_public",side_effect=[[contract],candles,[book],[book],[book]]), \
                 patch.object(study,"now_ms",side_effect=[close+1000]+[close+1200]*3):
                self.assertEqual(study.observe_market()[2] is not None,ok)

    def test_schedule_is_optional_and_constrained(self):
        row={"instId":study.INSTRUMENT,"ts":"300000","fundingTime":"1000000","nextFundingTime":"2000000"}
        for received,valid in ((300001,True),(700000,False),(250000,False)):
            with patch.object(study,"read_public",return_value=[row]), patch.object(study,"now_ms",return_value=received):
                self.assertEqual(study.funding_schedule() is not None,valid)
        with patch.object(study,"read_public",side_effect=OSError("unavailable")):
            self.assertIsNone(study.funding_schedule())

    def test_account_specific_currency_cannot_label_public_quotes(self):
        row={"instId":study.INSTRUMENT,"instType":"FUTURES","state":"live","settleCcy":"USDC",
             "ctType":"linear","ctValCcy":"BTC","ctVal":"1","minSz":".0001","lotSz":".0001"}
        with patch.object(study,"read_public",return_value=[row]):
            with self.assertRaisesRegex(ValueError,"unexpected Fib market"):
                study.observe_market()
