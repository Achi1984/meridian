import unittest
from flush20 import scan, H


def setup(wait=2, short=False):
    b = [(100, 101, 99, 100, 10)]*21 + [(100, 101, 90, 91, 40)]
    b += [(91, 93, 91, 92, 10)]*(wait-1) + [(92, 95, 92, 94, 10)]
    b += [(94, 95, 93, 94, 10)]*12
    if short:
        b = [(200-o, 200-l, 200-h, 200-c, v) for o,h,l,c,v in b]
    oi = {i*H:100 for i in range(18,22)}
    oi[22*H] = 95
    return [(i*H, *row) for i,row in enumerate(b)], oi


class CheckFlush(unittest.TestCase):
    def test_long(self):
        bars, oi = setup()
        rows, _ = scan(bars, {24*H:.03, 35*H:.01}, oi)
        self.assertEqual([r['lane'] for r in rows], ['flush', 'noOI'])
        r = rows[0]
        self.assertEqual((r['start'],r['end'],r['stop']), (24*H,35*H,89.5))
        self.assertAlmostEqual(r['funding'], -.94)

    def test_matching(self):
        bars, oi = setup()
        oi[22*H] = 95.01
        self.assertEqual([x['lane'] for x in scan(bars, {}, oi)[0]], ['noOI'])
        del oi[20*H]
        self.assertFalse(scan(bars, {}, oi)[0])

    def test_short(self):
        bars, oi = setup(short=True)
        self.assertFalse(scan(bars, {21*H:-.001}, oi)[0])
        bars[25] = (25*H, 113, 114, 98, 102, 10)
        r = scan(bars, {16*H:-.001,25*H:.01}, oi)[0][0]
        self.assertEqual((r['stop'],r['exit']), (110.5,113))
        self.assertAlmostEqual(r['funding'], 1.06)

    def test_limits(self):
        for wait in (6, 7):
            bars, oi = setup(wait)
            self.assertEqual(bool(scan(bars, {}, oi)[0]), wait == 6)
        bars, oi = setup()
        self.assertFalse(scan(bars[:-1], {}, oi)[0])
        bars[24] = (24*H, 94, 102, 89, 95, 10)
        self.assertEqual(scan(bars, {}, oi)[0][0]['exit'], 89.5)
        bars[24] = (24*H, 94, 102, 93, 95, 10)
        self.assertEqual(scan(bars, {}, oi)[0][0]['exit'], 100)
        bars[21] = (21*H,100,101,90,91,30)
        self.assertFalse(scan(bars, {}, oi)[0])
        bars[21] = (21*H,100,101,90,94,40)
        self.assertFalse(scan(bars, {}, oi)[0])
