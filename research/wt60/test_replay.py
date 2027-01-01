import unittest
from replay import replay, settle
from signals import candidates, failure, cascade, regime


class ReplayTest(unittest.TestCase):
    def test_return(self):
        self.assertEqual(failure([6,0,9,5],1,5,1),4)
        self.assertIsNone(failure([0]*4+[1],1,5,-1))
        self.assertEqual(failure([1],1,5,-1),1)

    def test_burst(self):
        self.assertEqual(cascade([(60,1),(0,1),(30,1)]),0)
        self.assertEqual(cascade([(59,-1),(0,-1),(30,-1)]*2),-1)
        self.assertEqual(cascade([(i,d) for i in range(3) for d in (1,-1)]),0)

    def test_regime(self):
        btc=[(1,1,1,1)]*97+[(1,2,1,2)]
        args=98,1,btc,{80:-.001,98:.1},[80,98]
        self.assertTrue(regime(*args,set(),{97:1,93:2}))
        self.assertFalse(regime(*args,{90},{97:1,93:2}))
        self.assertFalse(regime(*args,set(),{98:1,94:2}))

    def test_countdown(self):
        bars=[(100,101,99,100,10,5)]*105
        bars[96]=(100,103,99,102,25,15)
        bars[97]=(102,103,100,101,2,1)
        args='X',{'X':bars,'BTC':bars},{'X':{}},{'X':set()},{'X':{}},{'X':{96:[(t,1) for t in (1,2,3)]}}
        book=candidates(*args)
        self.assertEqual(book['joint'][0][:5],(98,-2.5,'X',96,-1))
        self.assertEqual(book['burst'][0][0],97)
        bars[98]=(100,200,1,100,10,5)
        self.assertEqual(candidates(*args)['joint'],book['joint'])

    def test_pair(self):
        bars=[(100,100,100,100,1,1)]*6
        bars[1]=(100,102,100,101,1,1)
        items=[(t,-3,'X',0,1,99,101) for t in (1,2)]
        args={'X':bars},{'X':{1:.2,2:.001}},{'X':set()}
        _,both=replay(*args,items,1,6,['plain','follow'])
        self.assertEqual(both['follow'][0],1)
        self.assertAlmostEqual(both['plain'][2],150-.1-.14)
        self.assertEqual(replay(*args,items,1,6,['follow'])[1]['follow'][0],2)
        args[2]['X'].add(2)
        self.assertEqual(replay(*args,items,1,6,['plain','follow'])[0],1)
