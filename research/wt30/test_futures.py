import unittest
from unittest.mock import patch
import futures as f


class TestArchive(unittest.TestCase):
    def test_liquidations(self):
        row = dict(symbol='SOLUSDT', exchange='binance-futures', price=101, amount=3,
                   timestamp=f.START*1000, local_timestamp=f.START*1000+100, side='buy')
        late = dict(row, local_timestamp=(f.START+f.BAR)*1000)
        self.assertEqual(f._pressure([row,dict(row, side='sell',amount=1),late],
                                     'SOLUSDT', f.START), {0:202})
        with self.assertRaises(ValueError):
            f._pressure([row], 'SUIUSDT', f.START)

    def test_calendar_and_base_volume(self):
        self.assertEqual(f.COUNT, 366*96)
        self.assertEqual(f._index(f.stamp(2025, 12)), 96)
        row = [f.START, 100, 103, 99, 101, 9, f.START+f.BAR-1, 909, 90, 6, 606]
        self.assertEqual(f._bar(row), (100,103,99,101,9,6))
        for v in (10, -1, 'nan'):
            row[9] = v
            with self.assertRaises(ValueError):
                f._bar(row)

    def test_oi_timestamp(self):
        header = ['create_time','symbol','sum_open_interest']
        records = [header, ['2025-11-30 00:05:00','SOLUSDT','10'],
                   ['2025-11-30 00:15:00','SOLUSDT','20']]
        self.assertEqual(f._observations(iter(records), 'SOLUSDT', f.START), {1:20})
        with self.assertRaises(ValueError):
            f._observations(iter(records+[records[-1]]), 'SOLUSDT', f.START)
        with self.assertRaises(ValueError):
            f._observations(iter(records), 'SUIUSDT', f.START)
        with patch.object(f, 'rows', side_effect=RuntimeError('absent')):
            self.assertEqual(f._daily(('SOL', f.START))[1], {})

    def test_funding_gap(self):
        step = 16*f.BAR
        self.assertEqual(f.gaps({f.START:4, f.START+2*step:4},f.START,f.START+3*step),
                         [f.START+step])
        self.assertEqual(f._index(f.START+step), 16)

    def test_full_grid(self):
        def rows(url, files):
            year, month = map(int,url[-11:-4].split('-'))
            t = max(f.START, f.stamp(year, month))
            end = f.stamp(year + (month==12), month%12+1)
            if 'fundingRate' in url:
                for i in range(t, end, 16*f.BAR):
                    if i != f.START + 16*f.BAR:
                        yield [i+5,4,-.0001]
            else:
                for i in range(t, end, f.BAR):
                    yield [i,100,103,99,101,9,i+f.BAR-1,909,90,6,606]
        with patch.object(f, 'rows', side_effect=rows):
            data, rates, missing, _ = f._market('SOL')
        self.assertEqual(len(data), f.COUNT)
        self.assertEqual(rates[0], -.0001)
        self.assertNotIn(16, rates)
        self.assertEqual(missing, {16})


if __name__ == '__main__':
    unittest.main()
