from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit import DAY, blocked, gaps, inspect_rows, read


def bar(t, scale=1000, price='1', adj=0):
    return f'{t},{price},1,1,1,1,{t+60*scale-1+adj},1,1,1,1,0'.encode()


class Audit(unittest.TestCase):
    def test_units(self):
        for scale in (1000, 1000000):
            self.assertEqual(inspect_rows([bar(60*scale, scale)], 60, 1, scale),
                             (bytearray([1]), [], []))

    def test_wrong_unit_and_grid(self):
        for stamp in (60000000, 60001, 0, 120000):
            with self.assertRaises(ValueError):
                inspect_rows([bar(stamp)], 60, 1, 1000)

    def test_duplicate_or_backwards(self):
        for t in (0, 60000):
            with self.assertRaises(ValueError):
                inspect_rows([bar(60000), bar(t)], 0, 2, 1000)

    def test_price(self):
        for p in ('0', '-1', 'NaN', 'inf'):
            with self.assertRaises(ValueError):
                inspect_rows([bar(0, price=p)], 0, 1, 1000)

    def test_partial_and_absent_separate(self):
        mask, short, _ = inspect_rows([bar(0, adj=-1), bar(180000)], 0, 4, 1000)
        self.assertEqual(short, [0])
        self.assertEqual(gaps(mask), [['2022-01-01T00:01Z','2022-01-01T00:02Z',2]])

    def test_shared_exit(self):
        mask = bytearray([1])*(DAY*2+1)
        self.assertEqual(blocked(mask), [])
        mask[DAY] = 0
        self.assertEqual(blocked(mask), [0, DAY])

    def test_last_exit(self):
        mask = bytearray([1])*DAY + b'\x00'
        self.assertEqual(blocked(mask), [0])
        self.assertEqual(gaps(mask)[0][2], 1)

    def test_checksum(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'data.zip'
            p.write_bytes(b'changed')
            p.with_suffix('.zip.CHECKSUM').write_text('0'*64 + '  data.zip')
            with self.assertRaisesRegex(ValueError, 'checksum'):
                read(p, 0, 1, 1000)
