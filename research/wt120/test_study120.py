import unittest
from study120 import flags,crowded,events_for,evaluate


class StudyTests(unittest.TestCase):
    def test_sides(self):
        self.assertEqual(flags(1,10,8,20,13,50,45),(True,True))
        self.assertEqual(flags(-1,10,2,20,13,50,50),(False,True))
        self.assertEqual(flags(-1,10,1,100,10,50,40),(True,False))
        self.assertEqual(flags(1,10,8,20,0,None,40),(False,True))
        self.assertEqual(flags(1,0,0,20,0,50,40),(True,False))

    def test_funding(self):
        rates={t:-.0001 for t in range(92)}
        rates[91]=.9
        times=list(rates)
        self.assertTrue(crowded(1,91,times,rates,set()))
        self.assertFalse(crowded(-1,91,times,rates,set()))
        self.assertIsNone(crowded(1,90,times,rates,set()))
        self.assertIsNone(crowded(1,91,times,rates,{5}))

    def test_delay(self):
        bars=[(100,101,99,100,10,5)]*105
        bars[100]=(100,101,99,100,10,9)
        events={'SOL':{100:[(0,1),(3,1),(59,1)]}}
        args='SOL',{s:bars for s in ['BTC','ETH','SOL']},{'SOL':{}},{'SOL':set()},{'SOL':{100:12,101:11}},events,97,105
        items=list(events_for(*args,[]))
        self.assertEqual(items,[(102,'SOL',-1,{'base','oi','fade','primary'})])
        bars[102]=(90,123,80,81,10,0)
        self.assertEqual(list(events_for(*args,[])),items)

    def test_paired(self):
        bars=[(100,101,99,100,10,5)]*5
        bars[1]=(100,102,100,101,10,5)
        items=[(t,'SOL',1,set()) for t in (1,2)]
        args=items,{'SOL':bars},{'SOL':{}},{'SOL':set()},1,5
        outcomes=evaluate(*args,['active','follow'])
        self.assertEqual(outcomes['active'][4],1)
        self.assertEqual(outcomes['follow'][4],1)
        self.assertEqual(evaluate(*args,['follow'])['follow'][4],2)
