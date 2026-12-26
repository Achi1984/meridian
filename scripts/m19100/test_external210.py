import unittest
from history import LOCK
from external210 import ERAS, DAY, STEP, replay, zscore

T=ERAS[0][1]


class Reversion(unittest.TestCase):
    def setUp(self):
        self.btc={T-i*DAY:100+(-1)**i for i in range(1,31)}
        self.btc.update({T:75,T+DAY:101})
        self.eth={t:100 for t in self.btc}

    def test_pair_prior_only(self):
        pair=[self.btc,self.eth]
        z=zscore(pair,T)
        self.btc[T+DAY]=10000
        self.assertEqual(z,zscore(pair,T))
        self.assertLess(z,-20)
        self.assertAlmostEqual(zscore([self.btc],T),-4.29,delta=.03)

    def test_both_legs_and_offset(self):
        a,b=T+STEP,T+DAY+STEP
        btc=(self.btc,{a:100,b:110,T+DAY:100},{T:.99,T+DAY:.001})
        eth=(self.eth,{a:50,b:45,T+DAY:50},{T+DAY:.003})
        row,=replay([btc,eth],T,T+2*DAY,14)
        q=500/1.0014
        self.assertEqual(row[:2],(a,b))
        self.assertAlmostEqual(row[3],.2*q)
        self.assertAlmostEqual(row[4],4*.0014*q)
        self.assertAlmostEqual(row[5],.002*q)
        self.assertAlmostEqual(row[2],row[3]-row[4]+row[5])
        inverse,=replay([eth,btc],T,T+2*DAY,14)
        self.assertEqual(inverse[-1],-1)
        self.assertAlmostEqual(row[2],inverse[2])

    def test_final_exit(self):
        b=T+DAY-STEP
        row,=replay([(self.btc,{T+STEP:100,b:100},{})],T,T+DAY,7)
        self.assertEqual(row[1],b)
        self.assertAlmostEqual(row[2],-1.4/1.0007)

    def test_timeout(self):
        self.btc.update({T+i*DAY:75-i for i in range(11)})
        b=T+10*DAY+STEP
        row,=replay([(self.btc,{T+STEP:100,b:90},{})],T,T+11*DAY,7)
        self.assertEqual(row[1],b)

    def test_lock(self):
        with self.assertRaisesRegex(ValueError,'locked'):
            replay([],T,LOCK,7)
