import unittest
from study340 import account,load,fixed
from wallet import weight


class Audit(unittest.TestCase):
    def test_minimum(self):
        self.assertEqual(weight([.1]*29),0)
        self.assertAlmostEqual(weight([.1]*30),.01)
        self.assertEqual(weight([-.1]*30),0)

    def test_calendar(self):
        _,data=load()
        for bp in (11,22):
            total,rows=account(data,'confirmed',bp)
            self.assertEqual((len(rows),total['eligible'],total['warmup']),(37,16,16))
            self.assertEqual([r['n_prior'] for r in rows if r['confirmed']],list(range(14,30)))
            self.assertEqual(total['end_usdt'],1000)

    def test_future(self):
        _,data=load()
        past=account(data,'hold',11)[1]
        data[-1][3][11]['hold']=.95
        changed=account(data,'hold',11)[1]
        self.assertEqual(changed[:-1],past[:-1])
        self.assertEqual(changed[-1]['margin'],past[-1]['margin'])

    def test_fixed(self):
        self.assertAlmostEqual(fixed([1,-1]),999.9)
        self.assertEqual(fixed([]),1000)
