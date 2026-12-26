from paper import *
import unittest
T=1798286400000
T-=T%Q
def snap(k):
    now=T+k*M+500
    return dict(now=now,t=now//Q*Q,signal=k==5,bid=1.1,ask=1.101,
        quote_ms=now-80,ct_val=10,asks=[(1.101,100),(1.102,2000)],bids=[(1.1,3000)],
        spread_bps=9,spot=.4,perp=.6,errors=[],funding={x:.0001 for x in range(T//(480*M)*480*M,now+1,480*M)},
        closes={T+j*M:1.2 if j==240 else 1.15 for j in range(0,k+1,15)},
        oi={T-5*M:100,T+235*M:101})
class Acceptance(unittest.TestCase):
    def test_roundtrip(self):
        from scripts.m199_reference.reference import pnl
        st=tick(start(T-1),snap(5))
        self.assertEqual(st,tick(json.loads(json.dumps(st)),snap(5)))
        for k in (240,300,480):
            st=tick(json.loads(json.dumps(st)),snap(k))
        for name,k in zip(NAMES,(240,480,300)):
            a=st['accounts'][name]
            self.assertEqual(len(a['trades']),1)
            x=a['trades'][0]
            self.assertEqual(x['exit'],T+k*M+500)
            usd=x['qty']*x['ask']
            self.assertLessEqual(usd*(1+FEE),1000)
            self.assertAlmostEqual(a['cash'],1000+usd*pnl(usd,x['ask'],x['bid'],[(m,r) for ts,m,r in x['events']]))
    def test_lock(self):
        with self.assertRaises(ValueError):start(LOCK)
        s=snap(5);s['t']=LOCK-540*M;s['now']=s['quote_ms']=s['t']+5*M
        self.assertEqual(tick(start(T-1),s)['signals'][0]['OI'],'year lock')
    def test_shallow(self):
        s=snap(5);s['asks']=s['asks'][:1]
        self.assertIsNone(buy(s,1000))
        self.assertEqual(price([(1.,100),(2.,200)],200),1.5)
    def test_stale(self):
        s=snap(5);s['quote_ms']-=20000
        with self.assertRaises(ValueError):tick(start(T-1),s)
    def test_missing_oi(self):
        st=tick(start(T-1),snap(5))
        s=snap(240);s['oi']={}
        for a in tick(st,s)['accounts'].values():self.assertIsNone(a['position'])
    def test_no_backfill(self):
        self.assertFalse(tick(start(T+1),snap(5))['signals'])
        s=snap(5);s['now']=s['quote_ms']=T+6*M
        self.assertEqual(tick(start(T-1),s)['signals'][0]['Adaptive'],'missed')
    def test_historical(self):
        from scripts.m199_reference.reference import independent
        import csv
        guard(clock())
        root=Path(__file__).resolve().parents[1]
        with (root/'m198'/'signals.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),123)
        for row in rows:
            b=json.loads(Path('/tmp/m195/paths/'+row['signal']+'.json').read_text())
            c={k:b[k-1]['close'] for k in range(210,421,30)}
            e=b[5]['open'];o=1+float(row['oi4'])
            expected=independent(e,c,1,o)
            for name in NAMES:
                k=240
                while k<480 and decides(name,dict(ask=e,initial_oi=1),c,k,o):
                    k=480 if name=='OI' else k+60
                self.assertEqual(k,expected[name])
                self.assertEqual(k,int(row[{'Control':'combo','OI':'oi','Adaptive':'price_exit'}[name]]) if name!='Control' else 240)
