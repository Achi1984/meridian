import unittest
from audit import reconstruct, verify


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.bars=[[100.,100.,100.,100.,10.] for _ in range(120)]
        self.rates=[[0,1,0.,100.],[1,1,-.005,100.],[2,1,-.01,100.]]
        self.row=dict(mode='combined',scenario='normal',bp=10,amount=50,minutes=120,
                      reason='time',partial='61',planned=5.105,fees=.1,funding=-.5,
                      penalty=0.,net=-.6)

    def test_depth_and_funding(self):
        p=reconstruct(self.bars,100,self.rates)
        verify(self.row,p,5000)
        for depth in (None,4900,float('nan')):
            with self.assertRaises(ValueError):
                verify(self.row,p,depth)
        with self.assertRaises(ValueError):
            verify(dict(self.row,net=0),p,5000)

    def test_stop_overrides_half_even_with_delay(self):
        self.bars[60][1]=111
        self.bars[66][0]=125
        p=reconstruct(self.bars,100,self.rates)
        verify(dict(self.row,scenario='extreme',bp=20,planned=5.21,minutes=66,
                    reason='stop',partial='',fees=.25,funding=-.25,net=-25.5),p,5000)

    def test_squeeze_before_funding(self):
        self.bars[59][3]=105
        for b in self.bars[45:60]:
            b[4]=20
        p=reconstruct(self.bars,100,self.rates)
        verify(dict(self.row,partial='60'),p,5000)

    def test_forced_exit(self):
        p=reconstruct(self.bars,100,self.rates)
        verify(dict(self.row,reason='liquidation',minutes=90,penalty=.125,
                    funding=-.25,net=-.475),p,5000)

    def test_gap(self):
        with self.assertRaises(ValueError):
            reconstruct(self.bars,100,self.rates[::2])
