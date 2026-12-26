import unittest
from check import panel,compare,STEP

class Checks(unittest.TestCase):
    def setUp(self):
        self.rows=[[str(i*STEP),'1','2','0.5','1.5','2','0','0','1'] for i in range(300)]
    def test_calendar(self):
        self.rows[51][0]=self.rows[52][0]
        self.assertRaises(ValueError,panel,self.rows,0,300)
    def test_incomplete(self):
        self.rows[99][-1]='0'
        self.assertRaises(ValueError,panel,self.rows,0,300)
    def test_price(self):
        self.rows[120][3]='1.2'
        self.assertRaises(ValueError,panel,self.rows,0,300)
    def test_first_trade(self):
        self.rows[0][1:6]=['3','3','3','3','0']
        points=panel(self.rows[::-1],0,300)
        bars={i*STEP:dict(time=i*STEP,open=1.,high=2.,low=.5,close=1.5,volume=30.) for i in range(0,300,15)}
        bars[0]['volume']=28.
        old={str(r['time']):r['open'] for r in points[:256]}
        compare(points,old,bars)
        bars[0]['volume']=3
        self.assertRaises(ValueError,compare,points,old,bars)
