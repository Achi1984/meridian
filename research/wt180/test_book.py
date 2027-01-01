import gzip
from io import BytesIO
import unittest
from unittest.mock import patch
if __package__:
    from . import book
else:
    import book

MS = 1704070800000  # 2024-01-01 01:00 UTC
T = MS * 1000
HEADER = 'exchange,symbol,timestamp,local_timestamp,ask_amount,ask_price,bid_price,bid_amount\n'


def row(x, y, bid=98, ask=99, size=6):
    return f'binance-futures,SOLUSDT,{T+x},{T+y},7,{ask},{bid},{size}\n'


class Book(unittest.TestCase):
    def run_check(self, data, entries=None):
        with patch.object(book, 'urlopen', return_value=BytesIO(
                gzip.compress((HEADER + data).encode()))) as get:
            result = book.check(entries or [(MS, 1, 2)])
            get.assert_called_once()
            self.assertTrue(get.call_args.args[0].full_url.endswith('/2024/01/01/SOLUSDT.csv.gz'))
            return result

    def test_future_and_out_of_order(self):
        data = row(-5, 0) + row(-20, -8, 92) + row(1, 0, 94) + row(0, 1, 96)
        self.assertEqual(self.run_check(data)[0][3:], [5, 98, 99, 6, 7])

    def test_stale_either_clock(self):
        for x, y in ((-1000001, -3), (-3, -1000001), (1, 2)):
            self.assertEqual(self.run_check(row(x, y))[0][3:], [None]*5)

    def test_boundary_and_preservation(self):
        entries = [(MS + 86400000, -1, 5), (MS, 1, 2), (MS, -1, 4)]
        result = self.run_check(row(-1000000, -1000000), entries)
        self.assertEqual([x[:3] for x in result], list(map(list, entries)))
        self.assertEqual(result[0][3:], [None]*5)
        self.assertEqual(result[1][3:], [1000000, 98, 99, 6, 7])
        self.assertEqual(result[1][3:], result[2][3:])

    def test_close_targets(self):
        entries = [(MS+1, 1, 3), (MS, 1, 2)]
        self.assertEqual([x[3] for x in self.run_check(row(-10, -5), entries)], [1010, 10])

    def test_bad_snapshot(self):
        self.assertEqual(self.run_check(row(-5, -4)+row(0, 0, 100))[0][3:], [None]*5)
        self.assertEqual(self.run_check(row(0, 0, size=''))[0][3:], [0, 98, 99, None, 7])


if __name__ == '__main__':
    unittest.main()
