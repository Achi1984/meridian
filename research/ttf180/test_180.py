import unittest
from experiment180 import *


class Rules(unittest.TestCase):
    def test_strict(self):
        for a,b,c,expected in [(100,120,126,True),(100,110,121,False),(100,105,105,False),(100,99,104,False)]:
            v = [a]*7+[b]*7+[c,9999]
            self.assertEqual(fading(v,15),expected)

    def test_bad_close(self):
        for v in ([1]*14,[1]*14+[0],[1]*14+[math.nan]):
            with self.assertRaises(ValueError):
                fading(v,len(v))

    def test_block(self):
        p = {15:{'BTC':1},22:{'BTC':.5}}
        args = p,{}, {},{15:True,22:False},{16:False}
        w = variant(args,'loss',[],{})[0]
        self.assertEqual(w,{15:{},22:{'BTC':.5}})
        self.assertEqual(p[15]['BTC'],1)

    def test_single_cut(self):
        args = {},{},{},{},{1:True,2:False,3:True,4:False}
        trail = {1:True,2:True}
        self.assertEqual(variant(args,'trail',[],trail)[-1],{1:True,2:True,3:True,4:False})
        self.assertEqual(variant(args,'base',[],trail)[-1],args[-1])

    def test_loss(self):
        self.assertEqual(engine.loss_factor([12,11,10]),.5)
        self.assertEqual(engine.loss_factor([12,11,11]),1)

    def test_alignment(self):
        self.assertEqual(len(set(TRANSFER)),len(COINS))
        self.assertEqual(set(TRANSFER)&set(COINS),{'BTC'})

    def test_control(self):
        p = {15:{'BTC':1}}
        args = p,{15:True},{},{15:False},{}
        v = [100]*7+[120]*7+[126]
        self.assertEqual(variant(args,'fade',v,{})[0][15]['BTC'],.5)
        self.assertEqual(variant(args,'base',v,{})[0][15]['BTC'],1)
