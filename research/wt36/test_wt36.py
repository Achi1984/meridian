import unittest
from wt36 import account, fill, pick, COINS


class TestBreakout(unittest.TestCase):
    def test_signal(self):
        bars = {s:[(100,101,99,100,10)]*21 for s in (*COINS,'BTC')}
        bars['SOL'][-1] = (100,103,99,102,25)
        self.assertIsNone(pick(bars,21))
        bars['BTC'][-1] = (100,101,99,101,10)
        self.assertEqual(pick(bars,21),(-2.5,'SOL',1))
        bars['SOL'][-1] = (100,103,99,102,24)
        self.assertIsNone(pick(bars,21))

    def test_exit(self):
        self.assertEqual(fill((100,104,97,102,1),100,1,False),(98.5,'sl'))
        self.assertEqual(fill((104,105,98,100,1),100,-1,False),(104,'gap'))
        self.assertEqual(fill((100,101,97,98,1),100,-1,False),(97.5,'tp'))

    def test_cost(self):
        result = account([(1,2,'SOL',1,100,102.5,'tp')],20,.0007)
        self.assertAlmostEqual(result[0],225-3000*.0007*2.025)


if __name__ == '__main__':
    unittest.main()
