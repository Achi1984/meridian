import datetime
import unittest
from simulation import daily, execute, ladder, simulate, ASSETS, weights, normalize, match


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

    def test_weights(self):
        levels = {k:{1:.25} for k in ASSETS[:3]}
        for mode in ('cash','gold'):
            w = weights(mode,levels,1)
            for k in ASSETS[:3]:
                self.assertAlmostEqual(w[k],.2+.4/12)
            self.assertAlmostEqual(w['GLD'],.3 if mode=='gold' else 0.)

    def test_exact_funding_and_reject_credit(self):
        d = '2022-01-03'
        data = {k:{d:(1,1)} for k in ASSETS}
        args = (data,{},{},(d,d),'hold',1)
        h = simulate(*args)
        self.assertAlmostEqual(h[0]['net_usd'],-h[0]['cost'])
        self.assertAlmostEqual(h[0]['avg_usd'],10000/1.002)
        for by_asset in (True,False):
            f = match(data,d,h,h,by_asset)
            self.assertAlmostEqual(simulate(*args,f)[0]['avg_usd'],h[0]['avg_usd'])
            f['GLD'] += 1
            self.assertIsNone(simulate(*args,f))

    def test_scaled_curve(self):
        active = ({'avg_usd':8000},[],[],[(8000,10000),(12000,10100)])
        hold = ({'avg_usd':4000,'net_usd':0,'dd_pct':0},)
        row = normalize(active,hold,('a','b'),1,'cash')
        self.assertAlmostEqual(row['dd_pct'],10)
        self.assertAlmostEqual(row['net_usd'],1050)
