import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import historical185 as h


class Historical(unittest.TestCase):
    def test_irregular_interval(self):
        times = [(h.START+j*4*h.STEP+11,k,0.01) for j,k in
                 [(0,8),(8,8),(12,4),(14,2),(16,2)]]
        self.assertEqual(len(h.settlements(times,h.START+h.DAY)),5)
        for bad in [times[:2]+times[3:],times[:-1],times+times[-1:]]:
            with self.assertRaises(ValueError):
                h.settlements(bad,h.START+h.DAY)

    def test_all_twelve_settlements(self):
        t = h.START+28*h.DAY
        prices = {t+h.STEP:100,t+h.DAY+h.STEP:110}
        rates = {t:0.99}
        for j in range(1,13):
            prices[t+j*8*h.STEP] = 100
            rates[t+j*8*h.STEP] = 0.001
        a,b,r7,r14,s = h.trade('SOL',t,prices,rates)
        self.assertEqual((a,b,s),(t+h.STEP,t+h.STEP+h.DAY,'SOL'))
        self.assertAlmostEqual(r7,(10-1.2-0.147)/100)
        self.assertAlmostEqual(r14,(10-1.2-0.294)/100)

    def test_bounds(self):
        for t in (h.START,h.START+28*h.DAY+1,h.END-h.DAY):
            with self.assertRaises(ValueError):
                h.trade('SOL',t,{}, {})
        with self.assertRaises(ValueError):
            h.source('/tmp','SOL','2027-01',False)

    def test_checksum(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'data.zip'
            p.write_bytes(b'changed')
            p.with_suffix('.zip.CHECKSUM').write_text('0'*64)
            with self.assertRaises(ValueError):
                h.checked(p)
