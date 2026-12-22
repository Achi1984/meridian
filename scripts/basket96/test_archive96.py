from hashlib import sha256
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
import zipfile

from archive96 import BAR, HOUR, START, END, candle, funding, rows, validate_grid


class Archives(TestCase):
    def test_calendar_and_candle(self):
        self.assertEqual((END-START)//BAR,17760)
        row = [START,2,3,1,2,5,START+BAR-1]
        self.assertEqual(candle(row)['time'],START)
        for i,bad in ((1,4),(3,'nan'),(6,START+BAR),(5,0)):
            corrupt = row.copy()
            corrupt[i] = bad
            with self.assertRaises(ValueError):
                candle(corrupt)

    def test_real_settlements(self):
        self.assertEqual(funding([START+3,8,-.0001]),(START,8,-.0001))
        with self.assertRaises(ValueError):
            funding([START+70_000,8,.01])
        validate_grid({0:8,8*HOUR:8,12*HOUR:4},0,16*HOUR)
        validate_grid({0:4,4*HOUR:4,8*HOUR:8},0,16*HOUR)
        for bad in ({},{0:8},{0:4,8*HOUR:4}):
            with self.assertRaises(ValueError):
                validate_grid(bad,0,16*HOUR)

    def test_checksum(self):
        raw = BytesIO()
        with zipfile.ZipFile(raw,'w') as archive:
            archive.writestr('x.csv','calc_time,funding_interval_hours,last_funding_rate\n1,8,0.01\n')
        data = raw.getvalue()
        with patch('archive96.download',side_effect=[sha256(data).hexdigest().encode(),data]):
            self.assertEqual(list(rows('test',{})),[['1','8','0.01']])
        with patch('archive96.download',side_effect=[b'bad',data]):
            with self.assertRaises(ValueError):
                list(rows('test',{}))
