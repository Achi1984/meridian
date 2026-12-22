import unittest
from unittest.mock import patch

import transfer as tr
from test_sweep import setup
from sweep import BAR, DAY


class Transfer(unittest.TestCase):
    def test_exact_funding_and_engine_parity(self):
        bars = setup(49)
        bars[-1]['high'] = 106
        costs = dict(fee_bps=5,slip_bps=2,tick=.01,funding={0:.001,32*BAR:.001})
        mask = tr.permits(bars,costs)
        expected = tr.sweep_run(bars,'LS06',costs,mask)
        actual = tr._short_cadence(bars,costs,mask,'ETH')
        self.assertEqual(actual,{k:expected[k] for k in actual})
        costs['funding'].update({16*BAR:.001,48*BAR:.001})
        trade, = tr._short_cadence(bars,costs,mask,'ETH')['trades']
        self.assertAlmostEqual(trade['funding'],trade['size']*100*.002)

    @patch('transfer._get')
    def test_archive(self,get):
        symbol = tr.MARKETS[0]
        specs = [dict(instId=symbol,instType='SWAP',ctType='linear',settleCcy='USDT',
                      tickSz='0.01',state='live')]
        rates = [dict(instId=symbol,realizedRate='0.001',fundingTime=str(i*BAR))
                 for i in (64,32,0)]
        candles = [[str(i*BAR),'100','101','99','100','5','','','1'] for i in reversed(range(96))]
        get.side_effect = [specs,rates,candles]
        bars,applied,tick,hours = tr._load(symbol,0,DAY)
        self.assertEqual((len(bars),len(applied),tick,hours),(96,3,.01,8))
        for bad in ([specs,rates[1:]],[specs,rates+[rates[0]]],[specs,rates,candles[1:]],
                    [specs,rates,[candles[0][:-1]+['0']]+candles[1:]]):
            get.side_effect = bad
            with self.assertRaises(ValueError):
                tr._load(symbol,0,DAY)

    @patch('transfer._load')
    def test_training(self,load):
        for bad in [('BTC',0,42*DAY),('ETH',0,43*DAY),('SOL',1,42*DAY+1)]:
            with self.assertRaises(ValueError):
                tr.run(*bad)
        load.assert_not_called()
        for asset,hours in [('ETH',8),('SOL',4)]:
            rates = dict.fromkeys(range(0,42*DAY,hours*tr.HOUR),.001)
            self.assertEqual(tr._interval(rates,0,42*DAY),hours)
            load.return_value = setup(42*96),rates,.01,hours
            report = tr.run(asset,0,42*DAY)
            self.assertEqual([(r['variant'],r['factor']) for r in report['results']],
                             [(v+'-'+asset,f) for v in ('LS07','LS14') for f in (1,2)])
            self.assertEqual(len(report['data']),64)
