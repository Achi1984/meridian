import unittest
from replay30 import triggers,combine,flags,BAR,COINS


class TestReplay(unittest.TestCase):
    def test_strict_break(self):
        bars=[(99,100,98,99,1)]*140
        volume=[1.0]*140
        bars[96]=(99,101,96,98,1)
        volume[96]=2
        self.assertEqual(list(triggers(bars,volume)),[97])
        bars[97]=(50,200,40,180,1)
        self.assertEqual(list(triggers(bars,volume)),[97])
        bars[96]=(99,100,96,98,1)
        self.assertEqual(list(triggers(bars,volume)),[])

    def test_cooldown(self):
        bars=[(99,100,98,99,1)]*170
        volume=[1.0]*170
        for j in (96,97,128):
            bars[j]=(99,150+j,96,98,1)
            volume[j]=2
        self.assertEqual(list(triggers(bars,volume)),[97,129])

    def test_conflict(self):
        self.assertEqual(combine({'A':True,'B':True},{'A':False,'C':False}),{'B':True,'C':False})

    def test_strict_relative_strength(self):
        b={c:[(1,1,1,1)]*100 for c in COINS+['BTC']}
        for c in COINS[:8]:
            b[c][96]=(1,2,1,2)
        eth={0:(1,1),96*BAR:(1,1)}
        self.assertEqual(flags(b,eth,97,97*BAR),(False,True))
        b[COINS[0]][96]=(1,1,1,1)
        self.assertEqual(flags(b,eth,97,97*BAR),(False,False))
