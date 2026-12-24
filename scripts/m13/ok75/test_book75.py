"""Synthetic public archive boundary checks."""
import io
import unittest
import zipfile
from book75 import extract, prior


def archive(rows):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        z.writestr('example.csv','timestamp,percentage,notional\n'+'\n'.join(rows))
    return buf.getvalue()


class BookTest(unittest.TestCase):
    def test_strictly_prior(self):
        r=dict(snapshots=[[-240.,1],[60.,2],[120.,3]])
        self.assertEqual(prior(r,1),[-240.,1])
        self.assertEqual(prior(r,2),[60.,2])
        self.assertEqual(prior(r,7),[120.,3])
        self.assertIsNone(prior(r,8))
        self.assertIsNone(prior(dict(snapshots=[]),1))

    def test_bands(self):
        a=archive(['2026-03-01 00:00:02,1,7',
                   '2026-03-01 00:00:53,1,9',
                   '2026-03-01 00:00:53,-1,88',
                   '2026-03-01 00:00:53,3,111',
                   '2026-03-01 00:00:05,1,11',
                   '2026-03-01 00:01:00,1,1000'])
        snap=extract(a,'2026-03-01',0)
        self.assertEqual(prior(dict(snapshots=snap),1),[53.,9.,None,111.,None,None])

    def test_last_window(self):
        a=archive(['2026-03-01 23:55:00,1,7','2026-03-01 23:59:59.5,1,9'])
        snap=extract(a,'2026-03-01',4)
        self.assertEqual(prior(dict(snapshots=snap),7200)[0],431999.5)
        self.assertRaises(ValueError,prior,dict(snapshots=snap),7201)

    def test_missing_and_invalid(self):
        for rows in [['2026-03-01 00:00:01,-1,30'],
                     ['2026-03-01 00:00:01,1,nan'],
                     ['2026-03-01 00:00:01,1,10','2026-03-01 00:00:01,1,11']]:
            self.assertRaises(ValueError,extract,archive(rows),'2026-03-01',0)
