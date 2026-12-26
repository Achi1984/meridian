import unittest
from rebuild import END,STEP,first,parse

def sample(t,unit):
    return [t*unit,2,4,1,3,100,(t+STEP)*unit-1,200,30,40,80,0]

class Candles(unittest.TestCase):
    def test_scales(self):
        for unit in (1,1000):
            t=END-STEP
            row=sample(t,unit)
            self.assertEqual(parse(row,unit),(t,2,3,100,40))
            row[6]+=1
            self.assertRaises(ValueError,parse,row,unit)
    def test_bad_values(self):
        for col,val in [(5,-1),(5,float('nan')),(9,101),(4,5)]:
            row=sample(END-STEP,1)
            row[col]=val
            self.assertRaises(ValueError,parse,row,1)
    def test_time(self):
        for t in (END,END-1):
            self.assertRaises(ValueError,parse,sample(t,1),1)
        self.assertEqual((END-first('ENA'))//STEP,92544)
        self.assertEqual((END-first('ETH'))//STEP,104160)
