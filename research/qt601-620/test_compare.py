import unittest
from compare620 import pd,order,select,account

class Test(unittest.TestCase):
    def setUp(self):
        self.x=pd.read_csv('ledger.csv',parse_dates=['start'])
        self.x['limit']=self.x.share.where(self.x.share>0)

    def test_calendar(self):
        self.assertEqual(len(self.x),1162)
        self.assertFalse(self.x.duplicated(['symbol','start','cost']).any())
        self.assertTrue(self.x.query('minutes==120').eval('base==stop').all())
        self.assertTrue(self.x.query('share==0').eval('base==0 and stop==0').all())

    def test_tick(self):
        self.assertEqual(str(order('ADA',.4083)), '0.4082')
        self.assertEqual(str(order('XLM',.4083)), '0.40821')

    def test_separate(self):
        x=self.x.query("cost==1 and symbol=='ALGO'")
        a=select(x,'skip')
        self.assertEqual(len(a),156)
        self.assertTrue(a.maker.eq(a.base).all())
        self.assertEqual(len(select(x,'stop')),289)
        self.assertEqual(x.nlargest(3,'base').failed.sum(),1)

    def test_account(self):
        x=self.x.query("cost==1 and symbol in ['ALGO','DOT']")
        self.assertAlmostEqual(account(select(x,'base'),2)['kelly'],9.532723475,places=6)
