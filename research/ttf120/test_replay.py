import unittest
from replay import *


class Checks(unittest.TestCase):
    def test_once(self):
        state = 'open'
        history = []
        for a,b in [(1,0),(1,1),(0,1),(1,0),(0,0),(1,1)]:
            state = action(state,a,b,True)
            history.append(state)
        self.assertEqual(history,['open','cut','cut','cut','back','back'])
        self.assertEqual(action('cut',False,False,False),'cut')

    def test_cash(self):
        for bp in (7,21):
            self.assertAlmostEqual(buy(100,12,bp/10000)*12*(1+bp/10000),100)

    def case(self,mode,lag=0,bp=0,mon=True):
        m = MON[0]
        d = {k:[(10,10,1)]*len(DAYS) for k in COINS}
        d['BTC'][m+1] = (20,20,1)
        plan = {t:{} for t in MON}
        plan[m] = {'BTC':.5}
        div = {t:t==m+1 or (mon and t==m) for t in range(m,m+7)}
        alerts = {('BTC',DAYS[t]):t==m for t in div}
        return simulate(d,plan,div,alerts,mode,bp,lag)

    def test_stacked(self):
        r,w,_ = self.case('combined')
        self.assertAlmostEqual(w[0],.125)
        self.assertEqual(r['events'],{'weekly_BTC':1,'midweek':1})

    def test_delay(self):
        r,w,_ = self.case('combined',lag=1)
        self.assertAlmostEqual(w[0],-.125)

    def test_monday_reserve(self):
        r,w,log = self.case('restore')
        self.assertEqual(len(log),1)
        self.assertEqual(log[0][2],250)
        self.assertEqual(log[0][0],str(DAYS[MON[0]+2]))
        self.assertAlmostEqual(w[0],0)

    def test_no_concurrence(self):
        r,w,log = self.case('restore',mon=False)
        self.assertEqual(log,[])
        self.assertEqual(r['events'],{})

    def test_fees(self):
        r,w,log = self.case('restore',bp=21)
        self.assertAlmostEqual(r['end']+r['cost'],1000,2)

    def test_daily_stays_reduced(self):
        r,w,log = self.case('daily')
        self.assertEqual(r['events'],{'weekly_BTC':1})
        self.assertEqual(log,[])

    def test_midweek(self):
        m = MON[0]
        d = {k:[(10,10,1)]*len(DAYS) for k in COINS}
        plan = {t:{} for t in MON}
        plan[m] = {'BTC':.5,'ETH':.5}
        flags = {t:t==m+1 for t in range(m,m+7)}
        alerts = {('BTC',DAYS[t]):v for t,v in flags.items()}
        r,w,log = simulate(d,plan,flags,alerts,'restore',7,0)
        self.assertEqual(len(log),2)
        self.assertEqual(r['events'],{'both':1,'restored':1})
        self.assertAlmostEqual(r['end']+r['cost'],1000,2)
