"""Offline unit tests. No fixtures enter the validation run."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/x) for x in ('wt180','wt150','wt120','wt90','wt60','wt36')]
import transfer as t


class Transfer(unittest.TestCase):
    def test_bounds(self):
        for task in [('WLD',2023,7),('SOL',2026,12),('BTC',2024,2),('SOL',2021,12)]:
            with self.assertRaises(ValueError):
                t.load(task)

    def test_missing_source(self):
        with patch.object(t.collect,'_sample',return_value=('SOL',{},'src',None,'missing')):
            with self.assertRaisesRegex(RuntimeError,'missing'):
                t.load(('SOL',2024,1))

    def test_utc(self):
        self.addCleanup(t._btc.cache_clear)
        t._btc.cache_clear()
        start = t.stamp(2024,2)
        n = 29*96
        pos = t.f._index(start)
        grid = {start+i*t.BAR:8 for i in range(0,n,32) if i!=32}
        rates = {t.index(k):.0001 for k in grid}
        def daily(task):
            s, day = task
            return s, {t.f._index(day):1}, {}, None
        def btc(s, day):
            return {t.index(day)+i:day+i*t.BAR for i in range(96)}, {}, None
        with patch.object(t.collect,'_sample',return_value=('SOL',{pos+95:[(0,1)]},'src','abc',None)), \
             patch.object(t.f,'_daily',side_effect=daily), \
             patch.object(t.history,'_month',return_value=('SOL',list(range(n)),grid,rates,{})), \
             patch.object(t,'_klines',side_effect=btc) as fetch:
            data = t.load(('SOL',2024,2))
            t.load(('SOL',2024,2))
            self.assertEqual(fetch.call_count,3)
        self.assertEqual(data['bars'][95:97],[None,0])
        self.assertEqual(len(data['bars']),96+n)
        self.assertEqual(data['gaps'],{128})
        self.assertEqual(min(data['rates']),96)
        self.assertEqual(set(data['oi']),{96,192})
        self.assertEqual(set(data['events']),{191})
        self.assertEqual(data['btc'],list(range(start-t.DAY,start+2*t.DAY,t.BAR)))


if __name__ == '__main__':
    unittest.main()
