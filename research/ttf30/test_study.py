import unittest
from study import COINS, signal, targets, rebalance, pressure, simulate, DAYS, MON


def example():
    return {k:[(10,10,1)]*201 for k in COINS}


class Checks(unittest.TestCase):
    def test_equal(self):
        self.assertEqual(signal(example(),200),('cash',0,None,None))

    def test_timing(self):
        d = example()
        d['BTC'][200] = (10,30,1)
        self.assertEqual(signal(d,200)[0],'cash')
        self.assertEqual(signal(d,201)[0],'weak')
        self.assertEqual(pressure(d['BTC'],200),0)

    def test_tie(self):
        d = example()
        for k in COINS[:4]:
            d[k][199] = (10,11,1)
        sig = signal(d,200)
        self.assertEqual(sig,('bull',3,'ETH',0))
        self.assertEqual(targets(sig,'full'),{'BTC':1})
        d['SOL'][199] = (10,12,1)
        self.assertEqual(targets(signal(d,200),'full'),{'BTC':.5,'SOL':.5})
        self.assertEqual(signal(d,200,'SOL')[0],'weak')

    def test_recovery(self):
        d = example()
        d['BTC'][:100] = [(20,20,1)]*100
        for k in COINS[:4]:
            d[k][199] = (10,11,1)
        self.assertEqual(signal(d,200)[0],'recovery')
        self.assertEqual(targets(signal(d,200),'full'),{'BTC':.5})

    def test_switch(self):
        net,turn = rebalance({'BTC':1000,'ETH':0},0,{'ETH':1},.0014)
        self.assertAlmostEqual(net,1000*.9986/1.0014)
        self.assertAlmostEqual(turn,1000+net)

    def test_no_trade(self):
        self.assertEqual(rebalance({'BTC':500},500,{'BTC':.5},.0007),(1000,0))

    def test_cash(self):
        d = {k:[(10,10,1)]*len(DAYS) for k in COINS}
        r,rows = simulate(d)
        self.assertEqual(len(rows),261)
        self.assertEqual(r['end'],1000)
        self.assertEqual(r['cost'],0)
        self.assertAlmostEqual(simulate(d,'hold')[0]['end'],1000*.9993/1.0007,places=2)

    def test_warmup(self):
        with self.assertRaises(ValueError):
            signal(example(),199)
