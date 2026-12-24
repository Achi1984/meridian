import unittest
from causes import trend,effect,sensitivity,decompose


class TestCauses(unittest.TestCase):
    def test_strict_lag(self):
        bars=[(1,1,1,1)]*98
        bars[97]=(1,1,1,.1)
        self.assertEqual(trend(bars,97),'other')
        bars[96]=(1,1,1,.9)
        self.assertEqual(trend(bars,97),'down')
        with self.assertRaises(ValueError):
            trend(bars,96)

    def test_attribution(self):
        self.assertEqual(effect('filled','conflict',True,-4),('direct',4))
        self.assertEqual(effect('filled','correlation',False,-4),('indirect',4))
        self.assertEqual(effect('capacity','filled',False,-4),('replacement',-4))
        self.assertEqual(effect('capacity','conflict',True,-4),('unchanged',0))
        with self.assertRaises(ValueError):
            effect('filled','conflict',False,100)

    def test_omit_absolute(self):
        row=sensitivity('test',[dict(x='a',value=-6),dict(x='b',value=5)],'x')
        self.assertEqual(row['without'],5)

    def test_mix(self):
        a=[dict(x='a',value=2),dict(x='b',value=7)]
        b=[dict(x='a',value=5)]*2
        self.assertEqual(decompose(a,b,'x'),dict(axis='x',count_effect=3.5,
            within_effect=4.5,unmatched=-7,delta=1))
