import unittest
from history import LOCK
from fade165 import START,STEP,M,_fill,enrich


class Fade(unittest.TestCase):
    def setUp(self):
        self.row=dict(coin='ETH',entry=START+12*STEP+5*M,first=60)
        self.bars=[dict(time=START+i*STEP,open=10,close=20,low=10,high=20) if i<8 else
                   dict(time=START+i*STEP,open=16,close=18,low=16,high=19) for i in range(16)]
        self.vol=[0]*12+[10,30,20,20]
        self.buy=[0]*12+[1,29,10,10]

    def test_exact_windows(self):
        _fill(self.row,self.bars+[{}],self.vol+[0],self.buy+[float('nan')])
        self.assertTrue(self.row['p'] and self.row['fade'])
        self.assertEqual((self.row['prior_share'],self.row['recent_share']),(.75,.5))
        self.buy[-1]=20
        _fill(self.row,self.bars,self.vol,self.buy)
        self.assertFalse(self.row['fade'])

    def test_missing(self):
        self.row['first']=None
        enrich(None,[self.row])
        self.assertEqual(tuple(self.row[k] for k in ('p','fade','prior_share','recent_share')),
                         (False,False,None,None))

    def test_reject(self):
        for entry in (LOCK,self.row['entry']+1):
            with self.assertRaises(ValueError):
                _fill(dict(self.row,entry=entry),self.bars,self.vol,self.buy)
        self.bars[-1]['time']+=STEP
        with self.assertRaises(ValueError):
            _fill(self.row,self.bars,self.vol,self.buy)

    def test_no_volume(self):
        with self.assertRaises(ValueError):
            _fill(self.row,self.bars,[0]*16,[0]*16)
