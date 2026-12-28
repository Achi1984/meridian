import unittest,sys
from accounts import check,LEVELS,unique
from audit import design,root,lock,gold,partial,execution,D
sys.path.insert(0,str(root/'raw105/obs'))
import horizon
class Tests(unittest.TestCase):
    def setUp(self):
        self.st=dict(mode='paper',after=1797800166,initial=1000,levels=LEVELS.copy())
        b=dict(start=1797800167,asof=1797800200)
        self.s=dict(**b,mode='paper',reported=1797800201,missing=0,accounts={})
        self.c=dict(base=b,stats={},missing=0)
        for k,t in LEVELS.items():
            shared=dict(cash=1001,trades=1,wins=1,fees=1,spread=0)
            a=dict(**shared,slip=0,mark=1001,pos=None,halted=False)
            if k=='V2':b['depth_test']=a
            else:self.c[k]=a
            self.c['stats'][k]={}
            self.s['accounts'][k]=dict(**shared,arm=k,threshold=t,initial=1000,asof=b['asof'],start=b['start'],metrics={},slippage=0,qty=0,symbol=None,side=None,net=1,realized=1)
    def runcheck(self):return check(self.st,self.c,self.s)
    def test_valid(self):self.assertFalse(self.runcheck()['live_verified'])
    def test_missing(self):
        del self.s['accounts']['V5']
        self.assertRaises(ValueError,self.runcheck)
    def test_mix(self):
        self.s['accounts']['V3']['start']=1797758734
        self.assertRaises(ValueError,self.runcheck)
    def test_tamper(self):
        self.c['base']['depth_test']['fees']=2
        self.assertRaises(ValueError,self.runcheck)
    def test_duplicate(self):self.assertRaises(ValueError,unique,[('V3',1),('V3',1)])
    def test_boundary(self):
        self.s['reported']=1798761600
        self.assertRaises(ValueError,self.runcheck)
    def test_no_mark(self):
        self.c['V4']['mark']=None
        self.assertRaises(ValueError,self.runcheck)
    def test_lock(self):self.assertFalse(lock()['approved'])
    def test_v2(self):
        v=partial()
        self.assertEqual(v['gaps']['net']+v['other']['net'],D('-7.1813'))
    def test_gold(self):
        self.assertEqual(gold()['XAU/USDT']['after14'],D('159.036390248'))
    def test_times(self):
        a=execution()
        self.assertEqual(a['wld_pre_observation'],18)
        self.assertEqual([x['lead_ms'] for x in a['stops']],[1471376,618004])
        self.assertTrue(all(x['stress_left']<0 for x in a['algo']))
    def test_plans(self):
        for k in (178,1000,5000):
            for p in (13,12,11):
                d=design(k,p/20)
                self.assertEqual((d['days'],d['wins']),horizon.minimum(k,p)[:2])
