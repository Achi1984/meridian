"""ECO159. Synthetic budget tests. All amounts in cents. No broker."""
import unittest,sys,tempfile
from pathlib import Path
from contextlib import closing
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/x) for x in ('end145','eco141-145')]
from budget import Request,Pool
T=1797979500000
class Shocks(unittest.TestCase):
    def test_down01(self):self.shock(1)
    def test_down05(self):self.shock(5)
    def test_down10(self):self.shock(10)
    def test_down20(self):self.shock(20)
    def shock(self,pct):
        # Synthetic 3 x 1,000, per-side fee 1, daily cap 200, per-lot reserve 30.
        with tempfile.TemporaryDirectory() as d:
            args=(d+'/test.db',500000,150000,450000,20000,{c:'risk' for c in 'ABCD'})
            with closing(Pool(*args)) as p:
                for c in 'ABC':
                    p.apply('r'+c,c,'reserve',request=Request(c,c,c,T,1,1,100000,3000,100),ts=T)
                    p.apply('i'+c,c,'entry_fill',1,ts=T,fee=100)
                for c in 'ABC':
                    p.apply('x'+c,c,'exit_request',1,ts=T+1)
                for c in 'ABC':
                    p.apply('f'+c,c,'exit_fill',1,ts=T+2,gross=-1000*pct,fee=100,cycle='x'+c)
            with closing(Pool(*args)) as p:
                self.assertEqual(p.state()['remaining'],20000-600-3000*pct)
                self.assertEqual(p.state()['risk'],0)
                candidate=Request('d','d','D',T+3,1,1,100000,3000,100)
                if pct>=10:
                    with self.assertRaisesRegex(ValueError,'daily risk'):
                        p.apply('d','d','reserve',request=candidate,ts=T+3)
                else:self.assertTrue(p.apply('d','d','reserve',request=candidate,ts=T+3))
    def test_open_gap(self):
        with closing(Pool(':memory:',500000,150000,450000,20000,{'A':'group','B':'group'})) as p:
            p.apply('r','A','reserve',request=Request('A','A','A',T,1,1,100000,3000,100),ts=T)
            p.apply('i','A','entry_fill',1,ts=T,fee=100)
            # Without a fill the prior model still admits B, even after a hypothetical 20% shock.
            self.assertEqual(p.state()['remaining'],16800)
            self.assertTrue(p.apply('b','B','reserve',request=Request('B','B','B',T,1,1,100000,3000,100),ts=T))
    def test_open_guard(self):
        from openrisk import assess
        from dataclasses import replace
        with closing(Pool(':memory:',500000,150000,450000,20000,{'A':'group'})) as p:
            r=Request('A','A','A',T,1,1,100000,3000,100)
            p.apply('r','A','reserve',request=r,ts=T)
            p.apply('i','A','entry_fill',1,ts=T,fee=100)
            s=p.state()
            for marks in ({},{'A':(T,80000)},{'A':(T-1,100000)},{'A':(T+11,100000)},{'A':(T,0)}):
                self.assertFalse(assess(s,{'A':r},marks,T+10,10,3200))
            self.assertTrue(assess(s,{'A':r},{'A':(T,97000)},T+10,10,16800))
            self.assertFalse(assess(s,{'A':replace(r,side=-1)},{'A':(T,120000)},T+10,10,3200))
    def test_pinned_preflight(self):
        import json,hashlib
        from openrisk import preflight
        limits=(500000,150000,450000,20000,{'A':'group','B':'group'})
        ev=[dict(message='r',token='A',action='reserve',request=vars(Request('A','A','A',T,1,1,100000,3000,100)),ts=T),
            dict(message='i',token='A',action='entry_fill',qty=1,fee=100,ts=T)]
        raw=json.dumps(dict(count=2,events=ev,limits=limits)).encode()
        pin=hashlib.sha256(raw).hexdigest()
        q=dict(message='b',token='B',action='reserve',request=Request('B','B','B',T,1,1,100000,3000,100),ts=T+5)
        for marks in ({'A':(T,80000)}, {'A':(T-1,99000)}, {'A':None}, {}):
            self.assertFalse(preflight(raw,pin,limits,q,marks,5))
        self.assertTrue(preflight(raw,pin,limits,q,{'A':(T,99000)},5))
        self.assertFalse(preflight(raw+b' ',pin,limits,q,{'A':(T,99000)},5))
if __name__=='__main__':unittest.main()
