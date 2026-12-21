"""Public OKX fixtures only, including same-millisecond pagination."""
import unittest
from unittest.mock import Mock, call

from feed108 import OKX, BAR, HOUR


SYMBOL = 'ETH-USDT-SWAP'
END = 24 * HOUR


class FeedTest(unittest.TestCase):
    def setUp(self):
        f = self.feed = OKX()
        f.now = lambda: END + 120_000
        row = dict(instId=SYMBOL, ctType='linear', state='live', settleCcy='USDT',
                   ctVal='0.1', ctValCcy='ETH', tickSz='0.01', lotSz='0.01', minSz='0.1')
        f._get = Mock(return_value=[row, dict(row, state='suspend')])
        self.assertEqual(f.instruments(), {'ETH': SYMBOL})
        f._get.reset_mock()

    def test_book(self):
        f = self.feed
        self.assertEqual(f.tick('ETH'), 0.01)
        self.assertAlmostEqual(f.minimum('ETH'), 0.01)
        self.assertAlmostEqual(f.lot('ETH'), 0.001)
        depth = dict(ts=str(f.now()-1), bids=[['99','30','0','3']], asks=[['101','50','0','2']])
        f._get.return_value = [depth]
        self.assertEqual(f.book('ETH')['bids'], [[99.,3.]])
        for bad in [dict(depth, ts=str(END)), dict(depth, bids=[['101','20']]),
                    dict(depth, bids=[['99','NaN']]), dict(depth, asks=[])]:
            f._get.return_value = [bad]
            self.assertRaises(ValueError, f.book, 'ETH')

    def test_candles(self):
        f = self.feed
        candle = [str(END-BAR), '9', '10', '7', '8', '50', '5', '44', '1']
        f._get.return_value = [candle]
        self.assertEqual(f.bars('ETH',END,1)[0], dict(time=END-BAR, open=9, high=10,
                                                    low=7, close=8, volume=5, quote=44))
        self.assertRaises(ValueError, f.bars, 'ETH', END, 2)
        candle[-1] = '0'
        self.assertRaises(ValueError, f.bars, 'ETH', END, 1)

    def test_tied_prints(self):
        f = self.feed
        trade = dict(instId=SYMBOL, ts=str(END), sz='30', px='99', side='sell', tradeId='55')
        f._get.side_effect = [[trade], [dict(trade, tradeId='54', side='buy'),
                                       dict(trade, tradeId='53', ts=str(END-1))]]
        tape = f.trades('ETH',END,END)
        self.assertEqual([x['a'] for x in tape], [54,55])
        self.assertEqual([x['m'] for x in tape], [False,True])
        self.assertEqual(float(tape[0]['q']), 3)
        self.assertEqual(f._get.call_args_list, [
            call('market/history-trades',instId=SYMBOL,type='2',after=END+1,limit=100),
            call('market/history-trades',instId=SYMBOL,type='1',after=55,limit=100)])
        for page in [[], [trade]]:
            f._get.side_effect = [[trade],page]
            self.assertRaises(ValueError,f.trades,'ETH',END,END)

    def test_funding(self):
        f = self.feed
        schedule = [dict(instId=SYMBOL, fundingTime=END+8*HOUR, nextFundingTime=END+16*HOUR)]
        row = dict(instId=SYMBOL, realizedRate='-0.0003', fundingRate='0.0001', fundingTime=END)
        mark = [[str(END),'101','102','98','100','1']]
        f._get.side_effect = [schedule, [row], mark]
        self.assertEqual(f.funding('ETH',END-1,END),
                         [dict(fundingTime=END,fundingRate=-.0003,markPrice=101)])
        self.assertEqual(f.funding('ETH',END-2,END-1), [])
        for bad in [[], [dict(row,fundingTime=END-8*HOUR)], [dict(row,realizedRate='NaN')]]:
            f._get.side_effect = [schedule, bad]
            self.assertRaises(ValueError,f.funding,'ETH',END-1,END)
