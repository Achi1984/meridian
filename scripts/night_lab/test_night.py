import unittest
from night import BAR, DAY, replay, factory, report
from verify import verify


class Failures(unittest.TestCase):
    def setUp(self):
        self.btc=[dict(time=i*BAR,open=100,close=100,high=100,low=100,volume=1) for i in range(5760)]
        self.bars=[b.copy() for b in self.btc]
        self.btc[123].update(high=102,close=101)
        self.rates={i*DAY//3:.001 for i in range(180)}

    def replay(self):
        return replay(self.btc,self.bars,self.rates,8)

    def test_settlement(self):
        rows=self.replay()
        verify(self.btc,self.bars,self.rates,rows)
        self.assertAlmostEqual(rows[0]['net'],-2.4)
        self.assertAlmostEqual(rows[0]['stress'],-3.8)
        for wrong in ([],rows+rows,[dict(rows[0],time=0)],[dict(rows[0],net=0)]):
            with self.assertRaises(ValueError):
                verify(self.btc,self.bars,self.rates,wrong)

    def test_gap(self):
        self.bars[120]['time']+=BAR
        with self.assertRaises(ValueError):
            self.replay()

    def test_funding_gap(self):
        self.rates.pop(0)
        with self.assertRaises(ValueError):
            self.replay()

    def test_bad_volume(self):
        for v in (0,float('nan')):
            self.bars[120]['volume']=v
            with self.assertRaises(ValueError):
                self.replay()

    def test_signals(self):
        self.bars[199].update(close=104,high=105,volume=2)
        self.bars[299].update(close=99,low=99,high=103,volume=2)
        rows=self.replay()
        verify(self.btc,self.bars,self.rates,rows)
        self.assertEqual([r['side'] for r in rows],[1,1,-1])
        self.assertEqual(list(factory(self.btc[:200],self.bars[:200],200)),[('runner',1)])

    def test_boundary(self):
        self.btc[4027].update(close=102,high=102)
        self.assertEqual(len(self.replay()),1)

    def test_crash(self):
        self.bars[128].update(open=60,low=59)
        rows=self.replay()
        self.assertEqual(rows[0]['gross'],-400)
        self.assertGreater(next(report(rows))['dd'],400)
