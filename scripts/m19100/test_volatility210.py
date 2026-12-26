import unittest
from unittest.mock import patch
import volatility210 as v


class Volatility(unittest.TestCase):
    def test_wilder(self):
        rows=[(10,11,9,10),(14,15,13,14),(7,8,6,7)]
        a=(13*2+5)/14
        self.assertEqual(v.ratios(rows),[.2,a/14,(13*a+8)/14/7])
        with self.assertRaises(ValueError):
            v.ratios([(2,1,1,1)])

    def test_no_future(self):
        start=v.p.START
        bars={start+i*v.p.BLOCK:(10,11,9,10) for i in range(18)}
        bars[start+v.DAY]=(10,100,9,10)
        checked=[]
        with patch.object(v.p,'END',start+3*v.DAY),patch.object(v,'algo',return_value=bars),patch.object(v.p,'build',return_value=(bars,{})):
            d=v.build(None,lambda *args:checked.append(args))
        self.assertEqual(list(d),[start+v.DAY,start+2*v.DAY])
        self.assertEqual(d[start+v.DAY],dict(b=False,v=False,sigma=dict.fromkeys(v.SYMBOLS,.4)))
        self.assertGreater(d[start+2*v.DAY]['sigma']['BTC'],.4)
        self.assertEqual([x[0] for x in checked],list(v.SYMBOLS))
        self.assertEqual(checked[0][1],list(bars.values()))
        self.assertEqual(checked[0][2][5],.2)

    def test_gap_and_lock(self):
        with patch.object(v.p,'build',return_value=({},{})),self.assertRaises(ValueError):
            v.build(None)
        with self.assertRaises(ValueError):
            v.archive('/tmp','2027-01')
