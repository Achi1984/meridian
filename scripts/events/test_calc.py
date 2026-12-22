import unittest
from calc import run, _summary


def sample(**kw):
    bars = [(100, 100.)] * 303
    bars[15] = (100., 100.5)
    bars[16] = (500., 200.)
    bars[17] = (200., 204.)
    bars[77] = (202., 205.)
    return dict(dict(day='2024-06-12', market='BTC', kind='CPI', surprise='lower',
                     bars=bars, funding=[]), **kw)


def select(rows, **kw):
    return next(r for r in rows if all(r[k] == v for k,v in kw.items()))


class EventTests(unittest.TestCase):
    def test_timing_and_cost(self):
        ledger,summary,reactions = run([sample(funding=[(16,.01,200.),(76,.001,210.)])])
        r = select(ledger, minutes=15, strategy='continue')
        self.assertEqual((r['move_bp'],r['entry'],r['exit']), (50,200,202))
        self.assertAlmostEqual(r['cost_bp'],20.1)
        self.assertAlmostEqual(r['net_bp'],100-20.1-10.5)
        self.assertAlmostEqual(r['stress_bp'],100-40.2-10.5)
        rev = select(ledger, minutes=15, strategy='overreaction')
        self.assertAlmostEqual(rev['net_bp'],-100-20.1+10.5)
        self.assertEqual(rev['side'],'short')
        pooled=select(summary,market='BTC',kind='ALL',minutes=15,period='2024-26',strategy='reverse')
        self.assertEqual(pooled['n'],1)
        self.assertIsNone(pooled['stress_ex5_bp'])
        self.assertFalse(pooled['both_pass'])

    def test_missing_and_flat(self):
        x=sample()
        x['bars'][16]=None
        ledger,summary,reactions=run([x])
        self.assertFalse(ledger)
        for t,n in [(15,1),(30,0)]:
            row=select(reactions,market='BTC',kind='CPI',minutes=t,period='2024-26',surprise='lower')
            self.assertEqual((row['events'],row['observed'],row['tradable']),(1,n,0))
        self.assertFalse(run([sample(funding=None)])[0])
        self.assertFalse(run([sample(bars=[(100,100)]*303)])[0])

    def test_last_horizon(self):
        x=sample(market='ES')
        x['bars'][240]=(100,99)
        x['bars'][242]=(5000,5000)
        x['bars'][302]=(4995,4995)
        r=select(run([x])[0],minutes=240,strategy='continue')
        self.assertAlmostEqual(r['cost_bp'],2*52.5/250000*10000)
        self.assertEqual(r['gross_bp'],10)
        x['bars'][301]=None
        self.assertFalse(any(z['minutes']==240 for z in run([x])[0]))

    def test_same_day_and_duplicate(self):
        a,b=sample(market='NQ'),sample(market='NQ',kind='FED',surprise='unknown')
        ledger,summary,_=run([a,b])
        self.assertEqual(select(summary,market='NQ',kind='ALL',minutes=15,
                                period='2024-26',strategy='continue')['n'],2)
        self.assertAlmostEqual(select(ledger,minutes=15)['cost_bp'],45/4000*10000)
        with self.assertRaises(ValueError):
            run([a,a])

    def test_trimming(self):
        rows=[dict(side='long' if i%2 else 'short',net_bp=i+1,stress_bp=i)
              for i in range(20)]
        result=_summary(rows)
        self.assertEqual((result['stress_ex5_bp'],result['net_ex5_bp'],result['status']),(7,8,'pass'))
        self.assertEqual(_summary(rows[1:])['status'],'too_small')
