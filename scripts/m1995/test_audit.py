import copy,json,unittest
from capture import capture,M,Q,LOCK,NAMES
from audit import report,cost,START,HORIZONS
from test_reference import audit,shortfall
T=START
E=T+5*M+1000
X=T+241*M
def book(t):return dict(last=t,bid=1,ask=1.01,quote=t-100,errors=[])
def example():
    p=dict(signal=T,entry=E,qty=100,ask=1.02,due=240,exit=X,bid=.99,
           events=[[T+60*M,1,.001]],funding=-.1,fees=.1407,net=-3.2407)
    a=dict(cash=996.7593,trades=[p],position=None)
    return dict(schema='ALGO-199.1',last=X,signals=[dict(t=T,at=E,**{n:'filled' for n in NAMES})],
                accounts={n:copy.deepcopy(a) for n in NAMES})
def row(ts):return dict(slot=ts//Q*Q,status='ok',sample=book(ts))
class Tests(unittest.TestCase):
    def test_cost(self):
        p=example()['accounts']['OI']['trades'][0]
        c=cost(p,{E:book(E),X:book(X)})
        for k,v in zip(['fees','funding','net'],audit(100,1.02,.99,[(1,.001)])):
            self.assertAlmostEqual(c[k],float(v))
        for t,k,f,side in [(E,'entry',1.02,'buy'),(X,'exit',.99,'sell')]:
            ref=shortfall(side,f,100,t,(t,t-100,1,1.01))
            self.assertAlmostEqual(c[k]['depth_usdt'],float(ref['usdt']))
        self.assertIsNone(cost(p,{E+1:book(E+1)})['entry'])
        p['fees']=0
        with self.assertRaises(ValueError):cost(p,{})
    def test_gap(self):
        r=report(example(),[row(E)],X+7*M)
        self.assertEqual(len(r['missing_observer']),15)
        self.assertFalse(r['stale_writer'])
        self.assertTrue(report(example(),[],X+21*M)['stale_writer'])
    def test_pairs(self):
        s=example()
        times=[row(T+(i+1)*M) for i in HORIZONS]
        s['last']=times[-1]['sample']['last']
        r=report(s,times,T+487*M)
        self.assertEqual(r['paired'],1)
        self.assertEqual(len(r['paired_bid_marks']),1)
        self.assertEqual(r['accounts']['Control']['rank'],1)
        self.assertFalse(report(s,times[:-1],T+487*M)['paired_bid_marks'])
    def test_missed_and_open(self):
        s=example()
        a=s['accounts']['Adaptive']
        a.update(position=a['trades'].pop(),cash=1000)
        s['accounts']['OI'].update(trades=[],cash=1000)
        s['signals'][0]['OI']='depth'
        r=report(s,[row(E),row(X)],X+7*M)
        self.assertEqual(r['accounts']['OI']['not_filled'],1)
        self.assertEqual(r['accounts']['Adaptive']['marks'],2)
        self.assertIsNone(r['accounts']['Control']['rank'])
    def test_bad(self):
        for rows,now in [([row(E),row(E)],X+7*M),([],LOCK),([row(X+Q)],X+7*M)]:
            with self.assertRaises(ValueError):report(example(),rows,now)
    def test_stale(self):
        s=example();s['paused']=False
        r=dict(active=True,ledger=chr(96)*3+'json\n'+json.dumps(s)+'\n'+chr(96)*3)
        self.assertEqual(capture(r,T+17*Q,T+17*Q+7*M)[0],'no_current_snapshot')
        with self.assertRaises(ValueError):capture(r,LOCK,LOCK+7*M)
