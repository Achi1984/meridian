import unittest
from decimal import Decimal as D
from study import decision, net, stats, veto, independent_check, parse


class Tests(unittest.TestCase):
    def setUp(self):
        self.day = [(1,2,1,1,0)]*1440
        self.day[719] = (1,2,1,2,-1)
        self.line = b'0,1,2,1,2,4,59999,7,10,1,2,0'

    def test_strict_cutoff(self):
        self.day[720] = (2,2,1,1,100)
        self.assertEqual(decision(self.day),('NS03',-1))

    def test_control(self):
        self.day[0] = (1,2,1,2,2)
        self.assertEqual(decision(self.day),('control',1))

    def test_ties(self):
        for close,flow in [(1,-1),(2,0)]:
            self.day[719] = (1,2,1,close,flow)
            self.assertEqual(decision(self.day)[0],'cash')

    def test_both_notionals(self):
        self.assertEqual(net(D(100),D(110),11), D('97.69'))
        self.assertEqual(net(D(100),D(100),33), D('-6.60'))

    def test_clock(self):
        self.assertEqual(parse(self.line,0,1000)[4],-2)
        for t,scale in [(60,1000),(0,1000000)]:
            with self.assertRaises(ValueError):
                parse(self.line,t,scale)

    def test_invalid_buy(self):
        with self.assertRaisesRegex(ValueError,'volume'):
            parse(self.line.replace(b'10,1,',b'10,5,'),0,1000)

    def test_minimum(self):
        with self.assertRaisesRegex(ValueError,'sample'):
            stats([D(1)]*29)

    def test_risk(self):
        v = [-5,10,-8,-2,4]+[0]*25
        a = stats(list(map(D,v)))
        self.assertEqual((a['dd'],a['ex3']),(10,-15))
        independent_check(v,a)
        with self.assertRaisesRegex(ValueError,'reference'):
            independent_check(v,dict(a,dd=9))

    def test_veto(self):
        a = dict(net=10,mean=1,ex3=0,dd=200)
        self.assertEqual(veto(a,a),['control','ex3'])
        self.assertEqual(veto(dict(a,net=0,dd=201),a),['cash','control','ex3','dd'])
