import io
import unittest
from unittest.mock import patch

import flow
from flow import BAR, DAY, OFFSET, MARKET


def tape(at, extra='', market=MARKET):
    header = 'instrument_name,trade_id,side,price,size,created_time,source\n'
    rows = [f'{market},{i},{"sell" if i%2 else "buy"},100,0.01,{at-BAR+(i//2)*18000},0\n'
            for i in reversed(range(100))]
    return io.BytesIO((header + ''.join(rows) + extra).encode())


class FlowTest(unittest.TestCase):
    def test_exact_split_and_classes(self):
        # Four 4-lot buckets with imbalance -1, -.5, 0, +.5.
        result = flow._metrics([-7, 3, -2, 3, -1], 4)
        self.assertEqual(result, dict(vpin=.5, entropy=2, classes=[1]*4))
        self.assertEqual(flow._metrics([13, -1, -1, -1], 4)['vpin'], .875)
        self.assertEqual(flow._metrics([1]*50)['entropy'], 0)

    def test_unsorted_ties_and_cutoff(self):
        at = DAY
        rows = tape(at, f'{MARKET},100,sell,100,999,{at},0\n')
        row = flow._read(rows, float('inf'), [at])[str(at)]
        self.assertEqual(row['prints'], 100)
        self.assertEqual(row['contracts'], 1)
        self.assertEqual(row['vpin'], 0)
        self.assertEqual(row['classes'], [0, 0, 50, 0])
        dup = tape(at, f'{MARKET},1,sell,100,1,{at-1},0\n')
        self.assertFalse(flow._read(dup, float('inf'), [at]))
        with self.assertRaises(ValueError):
            flow._read(tape(at, market='ETH-USDT-SWAP'), float('inf'), [at])

    def test_archive_boundary_cache_and_fetch_limit(self):
        at = 2*DAY - OFFSET
        with patch.object(flow.archive, '_file', return_value={'filename':'archive.zip'}) as fetch, \
                patch.object(flow.archive, '_stream', return_value=tape(at)):
            cache = flow.refresh([at], {})
            fetch.assert_called_once_with(1, at-DAY)
            self.assertEqual(cache[str(at)]['archive'], 'archive.zip')
            self.assertEqual(flow.refresh([at], cache), cache)
            self.assertEqual(fetch.call_count, 1)
        with patch.object(flow.archive, '_file', side_effect=TimeoutError) as fetch:
            self.assertFalse(flow.refresh([at, at+BAR, at+DAY+BAR], {}))
            self.assertEqual(fetch.call_count, 2)

    def test_gaps_and_corrupt_cache(self):
        raw = tape(DAY).read().splitlines(keepends=True)
        gap = io.BytesIO(b''.join(raw[:11] + raw[21:]))
        self.assertFalse(flow._read(gap, float('inf'), [DAY]))
        row = flow._read(tape(DAY), float('inf'), [DAY])[str(DAY)]
        for overwrite in (dict(vpin=None), dict(entropy=float('nan')), dict(last_ms=DAY)):
            self.assertFalse(flow._valid(dict(row, **overwrite), DAY))

    def test_amihud(self):
        bars = [dict(close=100), dict(close=101, volume=100)]
        self.assertAlmostEqual(flow.amihud(bars), .01/101)
        bars[-1]['quote_volume'] = 1e4
        self.assertAlmostEqual(flow.amihud(bars), 1e-6)
        bars[-1]['volume'] = 0
        self.assertIsNone(flow.amihud(bars))
        self.assertIsNone(flow.amihud([]))
