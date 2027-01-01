import datetime
import unittest
from portfolio import daily, execute, ladder, run, ASSETS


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

    def test_weekend_mark_and_liquidation(self):
        data = {k:{'2022-01-07':(1,1),'2022-01-10':(1,1)} for k in ASSETS}
        for k in ASSETS[:2]:
            data[k].update({'2022-01-08':(1,.5),'2022-01-09':(1,1)})
        row,_ = run(data,{},{},(2022,2022),'hold',1,False)
        self.assertAlmostEqual(row['cost'],28)
        self.assertAlmostEqual(row['net_usd'],-28)
        self.assertAlmostEqual(row['dd_pct'],20.23)
