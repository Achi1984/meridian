from unittest import TestCase
from unittest.mock import patch
import launch120 as l
from engine120 import initial

class Launch(TestCase):
    def test_age(self):
        self.assertEqual(l.candidates(1796083200000,{'A':[0,0,'2025-12-01'],'B':[0,0,'2025-12-02']}),['B'])

    def test_missing_month(self):
        t=1796083200000
        class Feed:
            def now(self): return t+32000
            def instruments(self): return {'BTC':'BTC-USDT-SWAP'}
            def bars(self,c,end,count):
                return [dict(time=end-i*l.BAR,high=1,low=1,open=1,close=1,volume=1,quote=1)
                        for i in range(count,0,-1)]
        with patch.object(l,'snapshot',side_effect=OSError):
            for variant in ('fixed','adaptive'):
                s,e=l.observe(initial(t,variant),Feed())
                self.assertEqual((s['eligible'],s['orders'],s['equity']),([],0,1000))
                self.assertIn('CMC fehlt',l.board(s))
