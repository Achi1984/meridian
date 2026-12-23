import unittest
from datetime import date,timedelta
from beta import evaluate,forecast,trade,summarize


def sample(i):
    return dict(day=str(date(2021,10,10)+timedelta(days=7*i)),btc=i*10,eth=i*5,
                gap=1+2*i,btc_vol=i,eth_vol=i,btc_oi=.01,eth_oi=None,
                entry=100,exit=102)


class TestBeta(unittest.TestCase):
    def test_past_only_and_threshold(self):
        history = [sample(i) for i in range(12)]
        now = dict(sample(12),gap=15)
        self.assertIsNone(forecast(history[:-1],now,'btc')['beta'])
        v = forecast(history,now,'btc')
        self.assertAlmostEqual(v['beta'],.2)
        self.assertAlmostEqual(v['alpha'],1)
        self.assertEqual(v['rest'],10)
        self.assertTrue(all(v[k] for k in ('signal','relative','volume','oi')))
        for gap in (0,-5,16,30):
            self.assertFalse(forecast(history,dict(now,gap=gap),'btc')['signal'])

    def test_window_and_missing(self):
        history = [sample(i) for i in range(28)]
        history[0]['gap'] = 99999
        history[24]['eth_vol'] = None
        v = forecast(history,sample(28),'eth')
        self.assertEqual(v['train_n'],26)
        self.assertAlmostEqual(v['beta'],.4)
        self.assertIsNone(v['oi'])
        self.assertIsNone(v['volume'])

    def test_costs(self):
        self.assertAlmostEqual(trade('A','NQ',25000,25000,1)['cost'],.3)
        self.assertAlmostEqual(trade('A','ES',6000,6000,1)['cost'],1)
        self.assertAlmostEqual(trade('B','ES',100,99,-1)['stress'],54.2)

    def test_warmup_and_pairs(self):
        history = [sample(i) for i in range(12)]
        d,l,s = evaluate({('B','NQ'):history+[dict(sample(12),gap=15)]})
        self.assertEqual(len(s),128)
        self.assertEqual(len(d),26)
        self.assertEqual(len(l),12)
        self.assertEqual({row['half'] for row in l},{1})
        self.assertTrue(all(row['status']=='too_small' for row in s))
        self.assertFalse(any(row['filter']=='oi' and row['coin']=='eth' for row in l))

    def test_trimmed_gate(self):
        rows = [dict(raw=v,net=v,stress=v,side=(-1)**i)
                for i,v in enumerate([20]*3+[-1]*17)]
        self.assertEqual(summarize(rows)['status'],'failed')
        self.assertEqual(summarize(rows[:-1])['status'],'too_small')
        self.assertEqual(summarize([dict(r,stress=1) for r in rows])['status'],'pass')
