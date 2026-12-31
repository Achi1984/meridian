import unittest
from unittest.mock import patch
from timing import ASSETS,SLOT,target,grid
from measure import measure

def row(delay=300000):
    r=dict(source='schedule',start=1,slot=0,observations={})
    for k in ASSETS:
        r['observations'][k]=dict(usable=True,raw=dict(instrument=k,started=2,
            request=delay-100,received=delay,book={'ts':str(delay-10)}))
    return r
class Timing(unittest.TestCase):
    def test_rollover(self):
        for m in [14,29,44,59]:
            for delta in [0,59999,60000,1090000]:
                self.assertEqual(target(m*60000+delta,f'{m} * * * *'),(m+1)*60000)
    def test_cutoff(self):
        r=row()
        r['observations'][ASSETS[1]]['raw']['received']+=1
        a=grid([r],0,SLOT)[0]
        self.assertEqual([a[k] for k in ASSETS],['usable','late'])
    def test_bad_clock(self):
        r=row()
        r['observations'][ASSETS[0]]['raw']['book']['ts']='500000'
        self.assertEqual(grid([r],0,SLOT)[0][ASSETS[0]],'clock')
    def test_missing(self):
        self.assertEqual(grid([dict(row(),source='manual')],0,SLOT)[0][ASSETS[0]],'missing')
        self.assertEqual(grid([row(),row()],0,SLOT)[0][ASSETS[0]],'duplicate')
        self.assertEqual(grid([row(SLOT+1)],0,2*SLOT)[1][ASSETS[0]],'missing')
    def test_no_retry(self):
        with self.assertRaises(ValueError):
            measure('schedule','59 * * * *',2)
    def test_early(self):
        with patch('measure.now',side_effect=[840000,840000,840000,900000,900000]),patch('measure.time.sleep') as wait,patch('measure.sample',return_value={}):
            r=measure('schedule','14 * * * *',1)
        self.assertEqual(r['slot'],r['start'])
        wait.assert_called_once()
