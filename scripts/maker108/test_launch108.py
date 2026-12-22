import unittest
from launch108 import observe, board, COINS
from engine108 import initial, BAR
from test_engine108 import Feed, bars, START


class Panel(Feed):
    missing = ()
    def now(self):
        return START+60_000
    def instruments(self):
        return {k:k for k in COINS[:42]}
    def bars(self,c,end):
        if c in self.missing:
            raise ValueError('gap')
        return bars(end,c=='ETH')


class Launch(unittest.TestCase):
    def test_isolated(self):
        s,events,sample=observe(initial(START),Panel())
        self.assertIn('42/50',board(s,sample))
        self.assertEqual(list(s['pending']),['ETH'])
        self.assertEqual(s['equity'],5000)
        self.assertEqual(observe(s,Panel())[1],[])
        f=Panel()
        f.missing=['ETH']
        self.assertRaises(ValueError,observe,s,f)
        f.missing=COINS[:5]
        self.assertRaises(ValueError,observe,initial(START),f)

    def test_sample_is_not_fill(self):
        s,events,sample=observe(initial(START+BAR),Panel())
        self.assertEqual(s['orders'],0)
        self.assertTrue(sample)
        self.assertEqual(events,[])

    def test_long_recovery(self):
        s,_,_=observe(initial(START),Panel())
        class Recovery(Panel):
            def now(self):
                return START+120*BAR+60_000
            def bars(self,c,end,count=97):
                b=bars(end,False)
                return [dict(b[0],time=end-i*BAR) for i in range(count,97,-1)]+b
        f=Recovery()
        updated,events,_=observe(s,f)
        self.assertEqual(updated['missed'],119)
        self.assertEqual(updated['expired'],1)
        f.now=lambda: START+290*BAR+60_000
        self.assertRaises(ValueError,observe,s,f)
