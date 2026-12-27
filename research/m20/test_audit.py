import unittest
from io import StringIO
import audit as a

T = 1798357500000
def fixture():
    return [[str(T+i*a.M),'1','2','1','2','1','','','1'] for i in (-31,-1,*range(7))]

class Audit(unittest.TestCase):
    def test_missing(self):
        for i in range(9):
            rows = fixture()
            del rows[i]
            with self.assertRaises(a.MissingMinutes):
                a.minutes(rows,T,T+8*a.M)

    def test_retry(self):
        rows = iter([fixture()[:-1],fixture()])
        self.assertEqual(a.reference(lambda n:next(rows),lambda:T+8*a.M,T)['opens'],[1]*7)
        with self.assertRaises(a.MissingMinutes):
            a.reference(lambda n:[],lambda:T+8*a.M,T)

    def test_incomplete(self):
        r = fixture()
        r[-1][8] = '0'
        with self.assertRaises(a.MissingMinutes):
            a.minutes(r,T,T+8*a.M)
        with self.assertRaises(ValueError):
            a.minutes(fixture()*2,T,T+8*a.M)

    def test_lock(self):
        with self.assertRaises(ValueError):
            a.reference(lambda n:self.fail(),lambda:a.LOCK,T)
        with self.assertRaises(ValueError):
            a.before(a.LOCK)

    def test_cost(self):
        self.assertAlmostEqual(a.net(10,2000,-2,14),5.2)
        with self.assertRaises(ValueError):
            a.net(0,-1,0,7)

    def test_risk(self):
        self.assertAlmostEqual(a.drawdown([100,a.marked(100,[(-1,20,39,1)]),110]),.2)
        for x in [[],[0],[float('nan')]]:
            with self.assertRaises(ValueError):
                a.drawdown(x)

    def test_quote(self):
        p = dict(signal=T,at=T+5,price=99,symbol='A',venue='v',side=-1)
        b = dict(at=T-10,received=T,bid=100,ask=101,symbol='A',venue='v')
        def run(book):
            return a.compare(T,'A',-1,100,p,[book],'v')
        self.assertAlmostEqual(run(b)['vs_quote_bp'],100)
        self.assertIsNone(run(dict(b,received=T+1)))
        self.assertIsNone(run(dict(b,at=T-10001)))
        self.assertIsNone(run(dict(b,venue='x')))

    def test_duplicate(self):
        row = ';'.join(['']*21)+'\n'
        with self.assertRaises(ValueError):
            a.inventory(StringIO(row*3),StringIO(),T)
