import unittest
from download import parse,START,STEP,END
from lead import compare,flags

class VolumeTest(unittest.TestCase):
    def test_scale(self):
        for venue,k in [('spot',1000),('perp',1)]:
            row=[START*k,0,0,0,0,'7.7',(START+STEP)*k-1]
            self.assertEqual(parse(row,venue),(START,7.7))
            row[0]+=1
            self.assertRaises(ValueError,parse,row,venue)
    def test_end(self):
        self.assertRaises(ValueError,parse,[END,0,0,0,0,1,END+STEP-1],'perp')
    def test_reference(self):
        self.assertEqual(flags([1]*96+[1.5,1.49]),[True,False])
        self.assertRaises(ValueError,flags,[0]*100)
    def test_forward(self):
        x=[0,1,1,0,0,1,0]
        y=[0,0,1,1,0,0,1]
        r=compare(x,y,0)
        self.assertEqual((r['n'],r['source_high_n'],r['next_hits_high'],r['next_hits_low']),(4,2,2,0))
        self.assertEqual(r['difference_pp'],100)
        self.assertRaises(ValueError,compare,x[:-1],y,0)
