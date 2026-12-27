from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import corr


class Correlation(unittest.TestCase):
    def test_exact_window(self):
        prices = {i:100.+i%3 for i in range(64)}
        self.assertAlmostEqual(corr.estimate(prices,prices,64),1)
        self.assertIsNone(corr.estimate(prices,prices,65))
        del prices[0]
        self.assertIsNone(corr.estimate(prices,prices,64))

    def test_only_completed_days(self):
        x = {i:100.+i%3 for i in range(64)}
        y = {i:20.+i%7 for i in range(64)}
        before = corr.estimate(x,y,64)
        x[64],y[64] = 100000.,.01
        self.assertEqual(before,corr.estimate(x,y,64))
        self.assertNotEqual(before,corr.estimate(x,y,65))

    def test_unknown_not_zero(self):
        x = {i:100.+i%3 for i in range(64)}
        y = {i:100. for i in range(64)}
        self.assertIsNone(corr.estimate(x,y,64))
        del x[17]
        self.assertIsNone(corr.estimate(x,x,64))

    def test_archive(self):
        with TemporaryDirectory() as root:
            p = Path(root)/'sample.zip'
            def write(rows):
                with ZipFile(p,'w') as archive:
                    archive.writestr('sample.csv',''.join(rows))
                p.with_suffix('.zip.CHECKSUM').write_text(sha256(p.read_bytes()).hexdigest())
            t = corr.START - corr.BAR
            def bar(k=1, vol=1):
                return f'{t*k},1,2,1,1.5,{vol},{corr.START*k-1}\n'
            for k in (1,1000):
                write([bar(k)])
                self.assertEqual(corr._read(p,'2022-01'),{t//corr.DAY:1.5})
            write([bar(vol=0)])
            self.assertEqual(corr._read(p,'2022-01'),{})
            write([bar(),bar()])
            with self.assertRaises(ValueError):
                corr._read(p,'2022-01')
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                corr._read(p,'2022-01')

    def test_lock(self):
        with TemporaryDirectory() as root:
            fn=corr.build(Path(root))
            self.assertIsNone(fn('SOL',corr.START))
            for t in (corr.START-1,corr.END):
                with self.assertRaises(ValueError):
                    fn('SOL',t)
            with self.assertRaises(ValueError):
                fn('ALGO',corr.START)
