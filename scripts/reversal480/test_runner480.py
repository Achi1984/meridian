from unittest import TestCase
from unittest.mock import patch
from runner480 import advance, START, DAY, BAR, VERSIONS


class Simulation(TestCase):
    def setUp(self):
        first=START//DAY*DAY-DAY
        self.i=(START-first)//BAR
        self.b=[dict(time=first+i*BAR,open=100,close=100,low=100,high=100,volume=1)
                for i in range(self.i+140)]
        self.trigger(0)

    def trigger(self,n):
        self.b[self.i+n-1].update(high=103,close=99,low=98,volume=2)

    def seed(self,c):
        return dict(version=VERSIONS[c],market=c+'-USDT-SWAP',minutes=480,mode='paper',
                    start=START,next=START,initial=1000,cash=1000,equity=1000,
                    position=None,closed=0,net=0,live=False,tail=None,
                    role='paper' if c in ('ENA','LTC') else 'forward')

    def run_to(self,state,n,c='ENA',rate=.001):
        b=self.b[:self.i+n]
        rates={x['time']:rate for x in b if not x['time']%(4*BAR)}
        return advance(state,b,rates,1,c)

    def test_roundtrip(self):
        for c in VERSIONS:
            initial=self.seed(c)
            mid,opened=self.run_to(initial,32,c)
            self.assertEqual(len(opened),1)
            self.assertEqual(mid['closed'],0)
            self.assertEqual(self.run_to(mid,32,c),(mid,[]))
            end,closed=self.run_to(mid,33,c)
            self.assertEqual((end,opened+closed),self.run_to(initial,33,c))
            self.assertAlmostEqual(end['cash'],990.60)
            self.assertEqual(closed[0]['funding'],8)
            self.assertEqual(closed[0]['exit_time'],START+32*BAR)
            self.assertIsNone(end['position'])
            self.assertAlmostEqual(closed[0]['stress'],-10.80)
            later,observed=self.run_to(end,97,c)
            self.assertEqual(observed[0]['action'],'comparison')
            self.assertEqual(len(observed[0]['paired']),5)
            self.assertAlmostEqual(observed[0]['paired']['480']['net'],end['net'])
            self.assertAlmostEqual(observed[0]['paired']['1440']['net'],-25.4)
            self.assertEqual(self.run_to(later,97,c),(later,[]))

    def test_overlap(self):
        self.trigger(32)
        s,events=self.run_to(self.seed('ENA'),129)
        self.assertEqual([e['action'] for e in events],['entry','exit','entry','exit','comparison','comparison'])
        self.assertEqual(s['closed'],2)
        self.assertAlmostEqual(events[-1]['amount'],990.60)
        self.assertAlmostEqual(events[-1]['paired']['480']['net'],events[3]['net'])
        self.assertEqual(s['pending'],[])

    def test_failed_comparison(self):
        expected,_=self.run_to(self.seed('ENA'),97)
        with patch('runner480.comparison',side_effect=ValueError):
            s,events=self.run_to(self.seed('ENA'),97)
            self.assertEqual(s,expected)
            self.assertIsNone(events[-1]['paired'])

    def test_block_wrong_account(self):
        for s in [self.seed('ICP'),dict(self.seed('ENA'),live=True),
                  dict(self.seed('ENA'),minutes=240),dict(self.seed('ENA'),cash=900),
                  dict(self.seed('ENA'),role='forward')]:
            with self.assertRaises(ValueError):
                self.run_to(s,2)

    def test_restart_revision(self):
        a,_=self.run_to(self.seed('ENA'),6)
        with self.assertRaises(ValueError):
            self.run_to(a,9,rate=.002)
        self.b[self.i]['high']=102
        with self.assertRaises(ValueError):
            self.run_to(a,9)

    def test_missing(self):
        s=self.seed('ENA')
        self.assertEqual(self.run_to(s,0),(s,[]))
        with self.assertRaises(ValueError):
            advance(s,self.b,{},8,'ENA')
        self.b[-1]['time']-=BAR
        with self.assertRaises(ValueError):
            self.run_to(s,140)
