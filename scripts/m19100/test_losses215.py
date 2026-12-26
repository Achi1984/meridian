import csv,unittest,math
from pathlib import Path
from losses215 import stats,validate,weekly
from history import LOCK

def read(path):
    with Path(__file__).with_name(path).open() as f:
        return list(csv.DictReader(f))

class Night(unittest.TestCase):
    def test_locked(self):
        with self.assertRaises(ValueError):
            stats([(LOCK,1)])
    def test_iso(self):
        self.assertEqual(stats([(1609459200000,2.),(1609545600000,-3.)])[:3],(-1.,1,None))
    def test_accounts(self):
        for v in ('early','OKX','Binance'):
            for bp in ('7','14'):
                rows=read(f'flows_{v}_{bp}_215.csv')
                totals=[r for r in read(f'weekly_{v}215.csv') if r['bp']==bp]
                for label in ('algo','183','algo_half','183_half'):
                    values=weekly([(int(r['exit_ms']),float(r['pnl'])) for r in rows if r['base']==label])
                    for r in totals:
                        y,w=r['week'].split('-W')
                        self.assertAlmostEqual(values.get((int(y),int(w)),0),float(r[label]),delta=1e-5)
                    self.assertAlmostEqual(math.fsum(values.values()),math.fsum(float(r[label]) for r in totals),delta=1e-4)
    def test_carry(self):
        for coin in ('BTC','ETH'):
            rows=read(f'flows_{coin}_220.csv')
            for r in read('carry220.csv'):
                if r['symbol']!=coin or r['rule']=='calendar':
                    continue
                sample=[x for x in rows if x['era']==r['era'] and x['bp']==r['bp']]
                self.assertEqual(len(sample),int(r['n']))
                self.assertAlmostEqual(math.fsum(float(x['net']) for x in sample),float(r['net']))
