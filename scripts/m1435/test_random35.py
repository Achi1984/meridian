import unittest
from random35 import START, STOP, COST, prepare, replay, groups


def trade(c, t=START, net=1., **kwargs):
    row = dict(id=(t,c), coin=c, t=t, end=t+14400, conflict=False,
               blocks=[], funding=[], net=net)
    row.update(kwargs)
    return row


class RandomTest(unittest.TestCase):
    def test_replacement(self):
        rows = prepare([trade('A'),trade('B',blocks=['A'],net=20.)])
        self.assertAlmostEqual(replay(rows,set())[0],1.)
        self.assertAlmostEqual(replay(rows,{0})[0],20.)

    def test_settlement(self):
        rows = prepare([trade('A',funding=[[START+900,5],[START+14400,-2]]),
                        trade('A',START+14400)])
        self.assertAlmostEqual(replay(rows,set())[0],2.)

    def test_open_funding_does_not_change_free_cash(self):
        for funding in (5., -5., 0.):
            with self.subTest(funding=funding):
                rows = prepare([trade('A',funding=[[START+900,funding]]),
                                trade('B'),trade('C'),trade('D',START+900,net=100.),
                                trade('E',START+900)])
                net,n = replay(rows,set())
                self.assertEqual(n,4)
                self.assertAlmostEqual(net,3+100*(4000-3*COST)/COST)

    def test_exit_net_includes_funding_once(self):
        rows = prepare([trade('A',funding=[[START+900,5]],net=-5),
                        trade('B',START+900),trade('C',START+900),
                        trade('D',START+14400),trade('E',START+14400,net=100.)])
        net,n = replay(rows,set())
        self.assertEqual(n,5)
        self.assertAlmostEqual(net,-5+3+100*(4000-5-3*COST)/COST)

    def test_strata(self):
        rows=[trade('A',conflict=True),trade('B'),trade('A',START+86400),
              trade('A',START+32*86400,conflict=True)]
        self.assertEqual(groups(rows,True),[([0,2],1),([1],0),([3],1)])
        self.assertEqual(groups(rows,False),[([0,1,2,3],2)])

    def test_guard(self):
        for rows in ([trade('A',STOP)], [trade('A'),trade('A')],
                     [trade('A',funding=[[START,1]])]):
            with self.assertRaises(ValueError):
                prepare(rows)
