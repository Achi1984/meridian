import unittest
import panel as p
from portfolio import budget,combine

class Control(unittest.TestCase):
    def test_grid(self):
        bars=[dict(time=i*p.src.BAR) for i in range(96)]
        rates=[(i*p.src.HOUR,8,0.) for i in (0,8,16)]
        def load(b,r):
            return p.validate('BTC',[(b,r,{})],0,p.DAY)
        self.assertEqual(len(load(bars,rates)[0]),96)
        for b,r in [(bars[:-1],rates),(bars,rates[:-1]),(bars,rates+rates[:1])]:
            self.assertRaises(ValueError,load,b,r)

    def test_shared(self):
        row=lambda x:dict(net=x,curve=[0,x],closed=2,open=0,top3=[4,3],stress=x-1,fees=1,funding=0)
        a=combine([(.5,row(-100)),(.5,row(100))],2)
        self.assertEqual((a['dd'],a['without3'],a['stress']),(0,-5.5,-1))
        self.assertRaises(ValueError,combine,[(.6,row(1)),(.6,row(2))],2)
        self.assertEqual(budget(dict(curve=[0]*1440)),.8)
        self.assertLess(budget(dict(curve=([0]*24+[100]*24)*30)),.11)
