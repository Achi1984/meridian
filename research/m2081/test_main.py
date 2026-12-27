import unittest, csv
from pathlib import Path
import math
from datetime import datetime,timezone
from features91 import features,allow,PEERS,D
from trades81 import stats
from gate96 import run_case
from claude82 import stats as check


def table(name):
    with Path(__file__).with_name(name+'.csv').open() as f:
        return list(csv.DictReader(f))

T=1643414400000
d=T//D

def panel():
    p={s:{d-8:100,d-1:110} for s in (*PEERS,'BTC')}
    p['BTC'][d-1]=105
    v={s:{i:1 for i in range(d-21,d)} for s in PEERS}
    return p,v


class Main(unittest.TestCase):
    def test_strict_gate(self):
        self.assertFalse(allow([1,1,0,0,0],2,1))
        self.assertFalse(allow([1]*5,1,1))
        self.assertTrue(allow([1,1,1,0,0],2,1))
        for value in (None,math.inf,math.nan):
            self.assertFalse(allow([1]*4+[value],2,1))
            self.assertFalse(allow([1]*5,2,value))

    def test_prior_only(self):
        p,v=panel()
        a=features('ETH',T,p,v)
        for s in p:
            p[s][d]=9999
        v['ETH'][d]=1e6
        self.assertEqual(a,features('ETH',T+D-1,p,v))
        self.assertAlmostEqual(a['vol_ratio'],1)
        self.assertAlmostEqual(a['excess'],.05)

    def test_missing(self):
        p,v=panel()
        del p['ADA'][d-1]
        del v['ETH'][d-4]
        a=features('ETH',T,p,v)
        self.assertFalse(a['passed'])
        self.assertIsNone(a['vol_ratio'])

    def test_lock(self):
        with self.assertRaises(ValueError):
            features('ETH',1796083200000,*panel())

    def test_no_replacement(self):
        p,v=panel()
        p['ADA'][d-1]=99
        rows=[[T,T+60000,.1,.09,'ADA'],[T+1,T+60000,.2,.19,'ETH']]
        cases=dict(run_case(('early',14,[],rows,{}),(p,v)))
        self.assertEqual(len(cases['fixed']),1)
        self.assertEqual(cases['gate'],[])

    def test_algo_intact(self):
        cases=dict(run_case(('early',14,[[T,T+60000,.1,.09,1]],[],{}),panel()))
        self.assertEqual(cases['fixed'],cases['gate'])
        self.assertEqual(len(cases['cash']),1)
        self.assertEqual(len(cases['algo_only']),2)

    def test_zero(self):
        self.assertEqual(stats([0,2,-3]),(1,1,1,2,-3,-1))
        self.assertEqual(stats([0,2,-3]),check([0,2,-3]))

    def test_accounting(self):
        for r in table('overview'):
            self.assertAlmostEqual(float(r['gross'])-float(r['cost'])+float(r['funding']),float(r['net']),5)
            self.assertEqual(sum(int(r[k]) for k in ['wins','losses','flat']),int(r['entries']))

    def test_control(self):
        gates=table('gates')
        self.assertEqual(len(gates),32)
        for r in table('overview'):
            if r['by']!='all':
                continue
            g=[v for v in gates if v['scope']=='rotation' and v['model']=='fixed' and
               v['era']==r['era'] and v['bp']==r['bp']]
            self.assertEqual(len(g),1)
            self.assertAlmostEqual(float(g[0]['net']),float(r['net']),5)
            self.assertEqual(g[0]['entries'],r['entries'])

    def test_rejections(self):
        for r in table('overview'):
            if (r['by'],r['group'])!=('leg','long'):
                continue
            s=[x for x in table('shadow') if x['era']==r['era'] and x['bp']==r['bp']]
            self.assertEqual(sum(int(x['entries']) for x in s),int(r['entries']))
            self.assertAlmostEqual(sum(float(x['net']) for x in s),float(r['net']),5)
