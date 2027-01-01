import unittest
import repeat as s

class TestResearch(unittest.TestCase):
    def test_past_only(self):
        rows=[dict(month=m,coin='X',net=n,relative=0,oi=None,rank=50,vol=3,btc=-.05)
              for m,n in zip(s.MONTHS[6:10],[1,1,-10,20])]
        s.classify(rows[::-1])
        self.assertEqual([x['pick']['combined'] for x in rows],[False,False,True,False])
        self.assertEqual(rows[2]['prior_avg'],1)
        self.assertEqual(rows[2]['score'],3)

    def test_omit_separately(self):
        a=s.stats([dict(net=i,double=5-i) for i in range(6)])
        self.assertEqual((a['ex5'],a['both']),(0,0))
        self.assertIsNone(s.stats([])['both'])

    def test_simultaneous(self):
        rows=[dict(t=0,net=x,**{f'p{i}':x for i in range(17)}) for x in (4,-5)]
        self.assertAlmostEqual(s.drawdown(rows),.1)

    def test_transfer(self):
        rows=s.load()
        s.classify(rows)
        for months,n,net in [(s.MONTHS[:8],608,-16.65566786),(s.MONTHS[8:],1091,-29.36868569)]:
            block=[r for r in rows if r['month'] in months]
            a=s.analyse(block,months)
            self.assertEqual(a[0]['n'],n)
            self.assertAlmostEqual(a[0]['net'],net)
            self.assertAlmostEqual(a[0]['control'],net)
            self.assertTrue(all(not r['passed'] for r in a))
            self.assertTrue(all(not r['pick']['combined'] or r['prior']>=2 for r in block))
