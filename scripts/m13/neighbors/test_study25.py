import unittest
from study25 import change,build
from datetime import date,timedelta

class Tests(unittest.TestCase):
    def test_timing(self):
        points={0:100.,5:100.,10:100.,20:95.,25:110.,30:190.}
        self.assertAlmostEqual(change(points,30),-5)
        self.assertAlmostEqual(change(points,31),10)
        self.assertIsNone(change(points,20))
        self.assertIsNone(change(points,None))
        del points[25]
        self.assertIsNone(change(points,31))

    def test_missing(self):
        for v in [None,0,float('nan'),float('inf'),-1]:
            self.assertIsNone(change({10:100,25:v},31))

    def test_direction(self):
        day=date(2025,1,1)
        daily={('X',day+timedelta(days=i)):100 for i in range(-15,6)}
        bars=[[100.,100.,100.,100.] for i in range(7200)]
        r=dict(day=str(day),coin='X',age=90,bars=bars,rates=[[m,8,.001,100] for m in range(0,7201,480)])
        bars[15]=[100,110,90,109]
        bars[16][0]=85
        x=build(r,daily)
        self.assertEqual((x.stop,x.part),((16,.85,'stop'),17))
        self.assertAlmostEqual(x.funding[-1],0.)
        r['age']=55
        bars[16][0]=120
        self.assertEqual(build(r,daily).stop,(16,1.2,'stop'))
        del daily['X',day+timedelta(days=5)]
        r['bars']=bars[:17]
        self.assertEqual(build(r,daily).stop,(16,1.2,'stop'))
        del r['rates'][1]
        self.assertEqual(build(r,daily),'funding gap')

class Archive(unittest.TestCase):
    def test_metric_text(self):
        import io,zipfile
        from unittest.mock import patch
        from collect2355 import fetch
        raw=io.BytesIO()
        with zipfile.ZipFile(raw,'w') as archive:
            archive.writestr('x.csv','create_time,sum_open_interest\n2025-01-01 00:00:00,123.4\n')
        raw.seek(0)
        with patch('urllib.request.urlopen',return_value=raw):
            self.assertEqual(fetch('TESTUSDT','2025-01-01','metrics'),[('2025-01-01 00:00:00','123.4')])
        fetch.cache_clear()
