import unittest
from depth import budget,sweep,measure,table,read,D
class Depth(unittest.TestCase):
    def test_exact_cap(self):
        self.assertEqual(budget({D('1'):100}),(99,1))
    def test_gap(self):
        self.assertRaises(ValueError,budget,{D('.01'):100})
    def test_thin(self):
        self.assertRaises(ValueError,sweep,{D('1'):1},2,True)
    def test_last_partial(self):
        self.assertEqual(sweep({D('1.2'):5,D('1'):2},3,True),(D('32'),2,D('1.2')))
    def test_bid_first(self):
        self.assertEqual(sweep({D('.9'):4,D('.98'):1},2,False),(D('18.8'),2,D('.9')))
    def test_flat(self):
        b={'asks':{D('1.01'):1},'bids':{D('.99'):1}}
        r=measure(b,b,1)
        self.assertEqual(r['total'],D('.214'))
        self.assertEqual(r['depth'],0)
    def test_both_clocks(self):
        for kind in ('static','paired'):
            rows=[r for r in table('ALGO200.csv') if r['kind']==kind]
            self.assertEqual(len(rows),11)
            self.assertEqual(sum(r['status']=='ok' for r in rows),9)
            for x in rows:
                if x['status']=='missing':
                    self.assertFalse(x['total'])
                    continue
                self.assertEqual(D(x['total']),sum(D(x[a]) for a in ('fees','depth','half_spreads')))
                self.assertLessEqual(D(x['buy'])+D(x['buy_fee']),1000)
                if kind=='static':
                    self.assertEqual(D(x['total']),D(x['buy'])-D(x['sell'])+D(x['fees']))
    def test_lock(self):
        y=read('year160.json')
        self.assertEqual((y['state'],y['authorized'],y['pinned_files']),('LOCKED',False,50))
if __name__=='__main__':unittest.main()
