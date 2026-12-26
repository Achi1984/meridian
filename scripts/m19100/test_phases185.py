import unittest
from history import LOCK
from phases185 import DAY,FIRST,_series,episodes


class Phases185(unittest.TestCase):
    def test_past_only(self):
        a=[-1.]*21+[1.]*7+[0.,0.]
        s,f=_series(a,a,FIRST)
        t=FIRST+28*DAY
        self.assertEqual((s[t],f[t]),('bear','bull'))
        a[28]=-100.
        x,y=_series(a,a,FIRST)
        self.assertEqual((s[t],f[t]),(x[t],y[t]))
        self.assertEqual(y[t+DAY],'sideways')

    def test_only_first_and_censor(self):
        slow={FIRST+i*DAY:'sideways' for i in range(10)}
        fast={t:'bull' for t in slow}
        slow[FIRST+7*DAY]='bull'
        result=list(episodes(slow,fast))
        self.assertEqual(len(result),2)
        self.assertEqual(result[0]['lag_days'],7)
        self.assertTrue(result[0]['confirmed'])
        self.assertTrue(result[1]['censored'])
        self.assertIsNone(result[1]['confirmed'])

    def test_day_eight_is_late(self):
        slow={FIRST+i*DAY:'bull' for i in range(9)}
        fast={t:'sideways' for t in slow}
        slow[FIRST+8*DAY]='sideways'
        r=list(episodes(slow,fast))
        self.assertEqual(len(r),1)
        self.assertFalse(r[0]['confirmed'])

    def test_bear_break(self):
        slow={FIRST+i*DAY:'sideways' for i in range(10)}
        fast={t:'bull' for t in slow}
        fast[FIRST+DAY]='bear'
        self.assertEqual(len(list(episodes(slow,fast))),2)

    def test_lock(self):
        with self.assertRaises(ValueError):
            list(episodes({LOCK:'sideways'},{LOCK:'bull'}))
        with self.assertRaises(ValueError):
            _series([0]*29,[0]*29,LOCK//DAY*DAY-28*DAY)
