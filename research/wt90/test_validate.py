import unittest
from validate import replay, streak
from history import _month
from unittest.mock import patch
import history as h


class Checks(unittest.TestCase):
    def test_loss(self):
        n,worst=streak([-.01,-.02,0,-.2,.1])
        self.assertEqual(n,2)
        self.assertAlmostEqual(worst,.2)
        self.assertEqual(streak([]),(0,0))

    def test_collision(self):
        bars=[(100,101,99,100,10,5)]*100
        bars[97]=(100,104,97,102,20,10)
        data={s:bars for s in ['BTC','SOL','ALGO']}
        book={s:[(97,0,s,96,1,99,101)] for s in ['SOL','ALGO']}
        rates={s:{} for s in book}
        gaps={s:set() for s in book}
        row,tape=replay('both','all',book,data,rates,gaps,97,100)
        self.assertEqual(row[2:6],[2,1,0,1])
        self.assertEqual(tape[0][0],'ALGO')
        self.assertEqual(tape[0][-1],'sl')
        self.assertEqual(replay('SOL','all',book,data,rates,gaps,97,100)[1][0][3],-1)

    def test_daily(self):
        def fake(url,files):
            daily='/daily/' in url
            if daily:
                self.assertIn('2021-12-31.zip',url)
            for i in range(96 if daily else 0,192 if daily else 160):
                t=h.START+i*h.BAR
                yield [t,10,11,9,10,20,t+h.BAR-1,200,2,10]
        with patch.object(h.f,'rows',side_effect=fake):
            self.assertEqual(len(_month(('BTC',(2021,12),(2022,1)))[1]),192)

    def test_no_halt_fill(self):
        data={'SOL':[(100,100,100,100,0,0)]*100}
        book={'SOL':[(97,0,'SOL',96,1,0,999)]}
        row,tape=replay('SOL','all',book,data,{'SOL':{}},{'SOL':set()},97,100)
        self.assertEqual((row[4],tape),(1,[]))
