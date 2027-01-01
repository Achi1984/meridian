import unittest
import tempfile
from pathlib import Path
from demo import fixture
from trader import target,rebalance,replay,summary,journal,forward


class TestTrader(unittest.TestCase):
    def setUp(self):
        self.cal,self.bars=fixture()
        self.events=replay(self.cal,self.bars[:160],'base')

    def test_warmup(self):
        self.assertIsNone(target([42.]*63))
        self.assertEqual(target([42.]*64),1)
        self.assertLess(target([1,2]*32),.05)

    def test_post_fee(self):
        for held in [0,20]:
            c,u,f=rebalance(500,held,100,.37,.0025)
            self.assertAlmostEqual(u*100/(c+100*u),.37)
            self.assertAlmostEqual(c+100*u+f,500+100*held)
            self.assertAlmostEqual(f,abs(u-held)*.25)

    def test_limits(self):
        for w in (-1,1.1,float('nan')):
            with self.assertRaises(ValueError):
                rebalance(100,0,100,w,.001)

    def test_timing(self):
        i=next(i for i,e in enumerate(self.events) if e['next_weight'] is not None)
        self.assertEqual(self.events[i]['units'],0)
        changed=self.bars[:i+1]+[(self.cal[i+1],200.)]
        run=replay(self.cal,changed,'base')
        self.assertEqual(run[:-1],self.events[:i+1])
        self.assertEqual(run[-1]['executed_weight'],self.events[i]['next_weight'])

    def test_invalid(self):
        for bars in (self.bars[1:4],self.bars[:1]*2,[(self.cal[0],float('nan'))],
                     [(self.cal[0],0)],self.bars):
            with self.assertRaises(ValueError):
                replay(self.cal,bars,'base')

    def test_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'journal'
            prefix=replay(self.cal,self.bars[:120],'base')
            self.assertEqual(journal(db,'a',prefix),120)
            self.assertEqual(journal(db,'a',self.events),40)
            for key,rows in [('b',self.events),('a',prefix),('a',[dict(self.events[0],close=1)]+self.events[1:])]:
                with self.assertRaises(ValueError):
                    journal(db,key,rows)
            self.assertEqual(journal(db,'a',self.events),0)

    def test_terminal(self):
        end=replay(self.cal,self.bars,'stress',True)
        self.assertAlmostEqual(summary(end)['units'],0)
        self.assertGreater(end[-1]['fee'],0)

    def test_forward(self):
        e=self.events
        self.assertIsNone(forward(e,e[-1]['date'])['return_pct'])
        with self.assertRaises(ValueError):
            forward(e,e[0]['date'])
        out=forward(e,e[119]['date'])
        self.assertEqual(out['sessions'],40)
        self.assertAlmostEqual(out['return_pct'],100*(e[-1]['equity']/e[119]['equity']-1))
