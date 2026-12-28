import unittest
from audit import D,audit,ceiling,fee,read
from close import verify_close
class Test(unittest.TestCase):
    def setUp(self):
        p=read('raw130/v12-algo-240.json')['position']
        self.row=dict(p,action='exit',exit_time=p['at']+14400000,price=p['entry'],exit_fee=p['entry_fee'],gross=0,net=-2*p['entry_fee'])
    def test_pending(self):self.assertIsNone(verify_close([])['net'])
    def test_synthetic(self):self.assertFalse(verify_close([self.row])['execution_verified'])
    def test_early(self):
        self.row['exit_time']-=1
        self.assertRaises(ValueError,verify_close,[self.row])
    def test_duplicate(self):self.assertRaises(ValueError,verify_close,[self.row]*2)
    def test_fee(self):
        self.row['exit_fee']=0
        self.assertRaises(ValueError,verify_close,[self.row])
    def test_bad_tick(self):self.assertRaises(ValueError,ceiling,D('.104351'),1000)
    def test_negative(self):self.assertRaises(ValueError,ceiling,D('.10435'),-1)
    def test_tiny(self):self.assertEqual(ceiling(D('.10435'),1)['lots'],0)
    def test_exact(self):self.assertEqual(ceiling(D('.10435'),D('1000.3727711'))['lots'],958)
    def test_stress(self):self.assertEqual(ceiling(D('.10435'),1000,14)['lots'],956)
    def test_clusters(self):
        d=audit()
        self.assertEqual(len(d['closed_times']),7)
        self.assertEqual(sum(r['n'] for r in d['accounts'].values()),19)
        self.assertEqual([k for k,r in d['accounts'].items() if r['ex_best']>0],[240])
        self.assertFalse(d['release'])
