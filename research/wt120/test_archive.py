import unittest
from unittest.mock import patch
import archive as a


class TestArchive(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len(a.SAMPLES),118)
        self.assertEqual(len(set(a.DAYS)),236)
        self.assertEqual(a.index(a.stamp(2022,1)),192)
        self.assertEqual(a.MONTHS[-2],(2026,11))
        for _,day in a.DAYS:
            self.assertEqual(a.index(day),a.f._index(day)+a.SHIFT)

    def test_warm(self):
        def rows(url,files):
            lo,hi=(a.stamp(2021,11),a.stamp(2021,12)) if '-2021-11' in url else (a.stamp(2021,12),a.stamp(2022,1))
            for t in range(lo,hi,32*a.BAR):
                yield (t,8,-.0001)
        with patch.object(a.f,'rows',side_effect=rows):
            rates=a._warm('ALGO',{})
            self.assertEqual(len(rates),177)
            self.assertEqual(max(rates),-32)
            self.assertEqual(rates[-32],-.0001)
