import unittest
from paper import advance, START, DAY, BAR, VERSIONS


class Paper(unittest.TestCase):
    def setUp(self):
        first=START//DAY*DAY-DAY
        self.i=(START-first)//BAR
        self.b=[dict(time=first+i*BAR,open=100,close=100,low=100,high=100,volume=1) for i in range(self.i+18)]
        self.b[self.i-1].update(high=103,close=99,low=98,volume=2)

    def seed(self,c):
        return dict(version=VERSIONS[c],market=c+'-USDT-SWAP',minutes=240,mode='paper',
                    start=START,next=START,initial=1000,cash=1000,equity=1000,
                    position=None,closed=0,net=0,live=False,tail=None)

    def run_to(self,state,n,c='ALGO',rate=.001):
        b=self.b[:self.i+n]
        rates={x['time']:rate for x in b if not x['time']%(4*BAR)}
        return advance(state,b,rates,1,c)

    def test_roundtrip(self):
        for c in VERSIONS:
            initial=self.seed(c)
            mid,opened=self.run_to(initial,16,c)
            self.assertEqual(len(opened),1)
            self.assertEqual(mid['closed'],0)
            self.assertEqual(self.run_to(mid,16,c),(mid,[]))
            end,closed=self.run_to(mid,17,c)
            self.assertEqual((end,opened+closed),self.run_to(initial,17,c))
            self.assertAlmostEqual(end['cash'],994.60)
            self.assertEqual(closed[0]['funding'],4)
            self.assertEqual(closed[0]['exit_time'],START+16*BAR)
            self.assertIsNone(end['position'])

    def test_shadow(self):
        from unittest.mock import patch
        s,events=self.run_to(self.seed('ICP'),17,'ICP')
        for row in events[-1]['alternatives'].values():
            self.assertAlmostEqual(row['net'],events[-1]['net'])
        with patch("study.exit_index",side_effect=ValueError("test")):
            new,other=self.run_to(self.seed("ICP"),17,"ICP")
        self.assertEqual(new,s)
        self.assertIsNone(other[-1]['alternatives'])
        self.assertEqual(other[-1]['research_error'],'ValueError')

    def test_block_wrong_account(self):
        for s in [self.seed('ICP'),dict(self.seed('ALGO'),live=True),
                  dict(self.seed('ALGO'),minutes=60),dict(self.seed('ALGO'),cash=900)]:
            with self.assertRaises(ValueError):
                self.run_to(s,2)

    def test_restart_revision(self):
        a,_=self.run_to(self.seed('ALGO'),6)
        with self.assertRaises(ValueError):
            self.run_to(a,9,rate=.002)
        self.b[self.i]['high']=102
        with self.assertRaises(ValueError):
            self.run_to(a,9)

    def test_warmup_and_missing(self):
        s=self.seed('ALGO')
        self.assertEqual(self.run_to(s,0),(s,[]))
        with self.assertRaises(ValueError):
            advance(s,self.b,{},8,'ALGO')
        self.b[-1]['time']-=BAR
        with self.assertRaises(ValueError):
            self.run_to(s,18)
