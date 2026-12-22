import datetime
import unittest
from compare import daily, execute, ladder, run, ASSETS, weights, orders, buy, MODES


class TestReserve(unittest.TestCase):
    def test_confirm_and_delay(self):
        rows = list(enumerate([100]*200+[50]*6+[150]*4))
        goals = ladder([(i,p,p) for i,p in rows])
        self.assertEqual([goals[i] for i in range(202,210)],
                         [1,.75,.75,.5,.5,.25,.25,.5])

    def test_lag_and_floor(self):
        rates = {'2021-11':.7, '2021-12':5.}
        day = datetime.date(2022,1,1)
        self.assertAlmostEqual(daily(day,rates,1)*365,.002)
        self.assertEqual(daily(day,rates,2),0.)

    def test_sell_first(self):
        units = {'a':0.,'b':10.}
        cash,vol,fee,cut = execute(('a','b'),{'a':50,'b':20},
            {'a':10,'b':10},units,0,{'a':.01,'b':.01})
        self.assertEqual(units,{'a':5,'b':2})
        self.assertAlmostEqual(cash,28.7)
        self.assertEqual((vol,fee,cut),(130,1.3,0))

    def test_cash_cap(self):
        units = dict.fromkeys('ab',0.)
        cash,vol,fee,cut = execute('ab',{'a':100,'b':200},
            {'a':1,'b':1},units,101,{'a':.01,'b':.01})
        self.assertEqual(cut,1)
        self.assertAlmostEqual(cash,0)
        self.assertAlmostEqual(vol+fee,101)
        self.assertAlmostEqual(units['b'],2*units['a'])

    def test_start_equal(self):
        for mode in MODES:
            self.assertEqual(weights(mode,{},1,1),weights('hold',{},1,1))

    def test_defense(self):
        levels = {k:{1:.25} for k in ASSETS}
        for mode,expected in [('dynamic_mix',.375),('core_mix',.15)]:
            w = weights(mode,levels,1,0)
            self.assertAlmostEqual(w['GLD'],expected)
            self.assertAlmostEqual(1-sum(w.values()),expected)

    def test_dollars_fixed_before_new_price(self):
        units = dict(zip(ASSETS,(0,0,10,0)))
        opening = dict.fromkeys(ASSETS,10)
        targets = dict(zip(ASSETS,(60,0,40,0)))
        sell,pending = orders(targets,opening,units)
        self.assertEqual(sell['QQQ'],40)
        fees = dict.fromkeys(ASSETS,0.)
        cash,*_ = execute(ASSETS,sell,opening,units,0,fees)
        self.assertEqual(cash,60)
        self.assertEqual(units['BTC-USD'],0)
        opening['BTC-USD'] = 20
        cash,*_ = buy(pending,opening,units,cash,fees)
        self.assertEqual(units['BTC-USD'],3)
        self.assertEqual(cash,0)

    def test_proportional(self):
        units = dict.fromkeys(ASSETS,0.)
        cash,vol,fee,cut = buy(dict.fromkeys(ASSETS,100),dict.fromkeys(ASSETS,1),
                               units,202,dict.fromkeys(ASSETS,.01))
        self.assertEqual((cash,vol,fee,cut),(0,200,2,1))
        self.assertEqual(set(units.values()),{50})
