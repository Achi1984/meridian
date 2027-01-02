import unittest
import audit51 as a

class Audit(unittest.TestCase):
    def setUp(self):
        self.x=a.rows('exits')
        self.s=a.read('snap')
        self.e=a.read('events')
    def calculate(self):
        return a.paper(self.x,self.s,self.e)
    def test_reference(self):
        r=self.calculate()
        for name,expected in zip(['algo-120/V12.61','algo-240/V12.67','wld-breakout-forward/baseline'],
            [(68.42,55.76,8.70,41.73),(41.70,30.46,-23.38,12.28),(6.50,.77,-10.88,-2.88)]):
            self.assertEqual(tuple(round(r[name][k],2) for k in ('net','doubled','no3','no_best_day')),expected)
        self.assertEqual(r['paired']['shared'],8)
        self.assertEqual(r['paired']['shared_exit_days'],6)
    def test_missing(self):
        self.x.pop()
        with self.assertRaises(ValueError):self.calculate()
    def test_duplicate(self):
        self.x[1]=self.x[0]
        with self.assertRaises(ValueError):self.calculate()
    def test_sign(self):
        self.x[3]['funding_paid']='-0.09982730412652245'
        with self.assertRaises(ValueError):self.calculate()
    def test_open_separate(self):
        r=self.calculate()['wld-breakout-forward/baseline']
        self.assertEqual(r['delayed'],22)
        self.assertLess(r['marked'],r['net'])
        self.s['paper-dashboard-data']['open']=0
        with self.assertRaises(ValueError):self.calculate()
    def test_conditional(self):
        self.e['algo-240'][0]['alternatives']['momentum']['stress']=123
        with self.assertRaises(ValueError):self.calculate()
    def test_complete_re(self):
        s=a.rows('scores')
        self.assertEqual(a.re134(s)['RE81']['RE134_wins']['dd'],8)
        with self.assertRaises(ValueError):a.re134([r for r in s if r['lag']=='1'])
    def test_missing_week(self):
        with self.assertRaises(ValueError):a.momentum(a.rows('weeks')[1:])
    def test_replay(self):
        self.assertEqual(a.report(),a.json.loads((a.ROOT/'report.json').read_text()))
