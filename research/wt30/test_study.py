import unittest
from study import scan,execute,account,size,pressure,check


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.data={s:[(100,101,99,100,10,5)]*100 for s in ('BTC','SOL')}
        for b in self.data.values():
            b[96]=(100,103,99,102,25,15)
            b[97]=(102,103,101,102,10,5)
            b[98]=(102,106,100,102,10,5)

    def test_confirm(self):
        def pick(i,m):
            return scan(self.data,i,m,{}, {})
        self.assertEqual(pick(97,'base'),(-2.5,'SOL',1))
        self.assertIsNone(pick(97,'short'))
        self.assertIsNone(pick(97,'confirm'))
        self.assertEqual(pick(98,'confirm'),pick(97,'base'))
        self.data['SOL'][97]=(102,103,99,100,2,1)
        self.assertIsNone(pick(98,'confirm'))
        self.assertEqual(pick(97,'flow'),pick(97,'base'))

    def test_pressure(self):
        self.assertFalse(pressure([],96,1,'oi',{96:2},{}))
        self.assertTrue(pressure([],96,1,'oi',{96:2,92:1},{}))
        self.assertTrue(pressure([],96,-1,'liq',{},{96:-5}))
        self.assertFalse(pressure([],96,-1,'liq',{},{97:-5}))

    def test_money(self):
        sig={i:scan(self.data,i,'base',{}, {}) for i in range(97,100)}
        trades=list(execute(self.data,sig,97,100))
        self.assertEqual(trades[0][-1],'sl')
        for gap in (set(),{98}):
            args=self.data,{'SOL':{97:.1,98:.001}},{'SOL':gap}
            result=account(*args,trades,'base')
            self.assertAlmostEqual(check(*args,97,100,trades),result[0])
            self.assertAlmostEqual(result[4],0 if gap else .1)
            self.assertEqual(result[2],len(gap))
        self.assertEqual(size('half',[],97,True,100,1),50)
        self.assertEqual(size('fixed',[],97,False,200,1),150)
