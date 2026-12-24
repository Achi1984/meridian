import unittest
from run60 import Desk

ORDER={'turnover':5,'week':'2023-01'}
START=1672617600000


def setup(k):
    desk=Desk(k,7)
    bars={'A':[(100+i,100+i,100+i,100+i,1) for i in range(180)]}
    rates={'A':{132:.001,140:-.001}}
    for i in range(100,132):
        desk.step(START,i,bars,rates,{'A':ORDER} if i==100 else {})
    return desk,bars,rates


class PriorityTest(unittest.TestCase):
    def test_partial_does_not_free_slot(self):
        desk,b,r=setup('half')
        desk.step(START,132,b,r,{'A':ORDER})
        self.assertEqual(desk.open['A'].amount,500)
        self.assertEqual(desk.blocked[START,132,'A'],'same')
        for i in range(133,165):
            desk.step(START,i,b,r,{})
        expected=2.5*(232+264)-1000-.0007*(1000+2.5*(232+264))-1.16+.6
        self.assertAlmostEqual(desk.cash,4000+expected)
        self.assertEqual(len(desk.done),1)

    def test_reentry(self):
        desk,b,r=setup('rotate')
        desk.step(START,132,b,r,{'A':ORDER})
        self.assertEqual(desk.open['A'].amount,1000)
        self.assertEqual(desk.count['switches'],1)
        self.assertAlmostEqual(desk.done[START,100,'A'],160-1.16-.0007*2160)

    def test_rank_and_correlation(self):
        desk,b,r=setup('priority')
        b['B']=b['A']
        r['B']={}
        desk.step(START,132,b,r,{'A':ORDER,'B':dict(ORDER,turnover=8)})
        self.assertEqual(list(desk.open),['B'])
        self.assertEqual(desk.blocked[START,132,'A'],'correlation')
        self.assertEqual(desk.count['switches'],1)

    def test_no_early_switch(self):
        desk,b,r=setup('priority')
        b['A'][131]=(231,231,190,190,1)
        desk.step(START,132,b,r,{'A':ORDER})
        self.assertEqual(desk.count['switches'],0)
        self.assertEqual(desk.open['A'].key[1],132)
