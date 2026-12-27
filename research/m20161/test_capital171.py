import unittest
from capital171 import scale, passes, check, engine


class Capital(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(base=engine.A,sleeve='algo',size=450,pnl=10),
                   dict(base=engine.B,sleeve='long',size=200,pnl=-5)]

    def test_scale(self):
        rows=list(scale(self.rows,400))
        self.assertEqual([(r['size'],r['pnl']) for r in rows],[(360,8),(240,-6)])
        self.assertEqual(list(scale(self.rows,500)),self.rows)
        self.assertEqual(self.rows[0]['size'],450)

    def test_reject(self):
        with self.assertRaises(ValueError):
            list(scale(self.rows,600))
        with self.assertRaises(ValueError):
            list(scale([dict(self.rows[0],base=engine.B)],400))

    def test_thresholds(self):
        self.assertTrue(passes(5,1,2,1,14.999))
        self.assertFalse(passes(5,1,2,1,15))
        for i in range(4):
            args=[1,1,1,1,10]
            args[i]=0
            self.assertFalse(passes(*args))

    def test_reference(self):
        ref=dict(entries=1,net=5,without5weeks=0,dd15_pct=1,missing=0,cost=1,funding=0)
        check(ref,ref)
        with self.assertRaises(ValueError):
            check(dict(ref,net=4),ref)
