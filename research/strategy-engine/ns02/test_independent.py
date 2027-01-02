import unittest
from independent import windows,DAY,EPOCH,quote,net,D
from datetime import timedelta,date


class Independent(unittest.TestCase):
    def test_calendar(self):
        periods=list(windows())
        self.assertEqual(len(periods),118)
        self.assertEqual(periods[0][:2],('2022-02','turn'))
        self.assertEqual(periods[-1][:2],('2026-12','control'))
        for i,(month,arm,a,b) in enumerate(periods):
            self.assertEqual(b-a,5760)
            end=EPOCH+timedelta(days=b//DAY)
            self.assertEqual(end.isoformat(),month+('-04' if arm=='turn' else '-18'))
            if arm=='control':
                self.assertEqual(a-periods[i-1][2],14*DAY)
            if i:
                self.assertGreater(a,periods[i-1][3])
        leap=next(a for m,k,a,_ in periods if (m,k)==('2024-03','turn'))
        self.assertEqual(EPOCH+timedelta(days=leap//DAY),date(2024,2,29))

    def test_fees(self):
        self.assertEqual(net(D(1),D(1),11),D('-2.2'))
        self.assertEqual(net(D(100),D(110),33),D('93.07'))
        self.assertEqual(net(D(50),D(45),11),D('-102.09'))

    def test_candles(self):
        line=b'0,1,1,1,1,1,59999,1,1,1,1,0'
        self.assertEqual(quote(line,60000,True),1)
        for bad in [line.replace(b'59999',b'59998'),line.replace(b'1,59999',b'0,59999'),line.replace(b'0,1',b'0,2')]:
            with self.assertRaises(ValueError):
                quote(bad,60000,True)
