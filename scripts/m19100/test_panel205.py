import unittest
from history import LOCK
from panel205 import _parse, START, END, STEP, BLOCK, aggregate, source, supplement


def row(t=START,scale=1):
    return [t*scale,2,4,1,3,100,(t+STEP)*scale-1]


class SpotPanel(unittest.TestCase):
    def test_microsecond_boundary(self):
        self.assertEqual(_parse(row()),_parse(row(scale=1000)))
        self.assertEqual(_parse(row(END-STEP))[0],END-STEP)

    def test_known_internal_timestamp(self):
        r=row(1640321100000)
        r[-1]=1640322000475
        self.assertEqual(_parse(r)[0],r[0])
        r=row()
        r[-1]+=476
        with self.assertRaises(ValueError):
            _parse(r)

    def test_grid(self):
        data={START+i*STEP:(i+2,i+4,i+1,i+3,1) for i in range(16)}
        bars,opens=aggregate(data,START,START+BLOCK)
        self.assertEqual(bars,{START:(2,19,1,18)})
        self.assertEqual(len(opens),16)
        data[START+STEP]=(2,3000,1,2,0)
        bars,opens=aggregate(data,START,START+BLOCK)
        self.assertNotIn(START+STEP,opens)
        self.assertEqual(bars[START][1],19)
        del data[START+2*STEP]
        self.assertEqual(aggregate(data,START,START+BLOCK)[0],{})

    def test_cutoff(self):
        with self.assertRaises(ValueError):
            _parse(row(LOCK))
        with self.assertRaises(ValueError):
            source('/tmp','BTC','2027-01')
        with self.assertRaises(ValueError):
            supplement('/tmp','BTC','2027-01-01')
