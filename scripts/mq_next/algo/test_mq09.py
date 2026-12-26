import unittest
from unittest.mock import patch
from datetime import datetime
import csv

if __package__:
    from . import replay as mq
else:
    import replay as mq


class MQ09Test(unittest.TestCase):
    def test_calendar(self):
        with patch.object(mq, 'datetime') as clock:
            clock.now.return_value = datetime(2027,1,1)
            with self.assertRaises(ValueError):
                mq.gate()

    def test_annual_accounting(self):
        mq.annual()

    def test_episodes(self):
        self.assertEqual(list(mq.cluster([1,96,191,287]).values()),[1,1,1,2])
        self.assertEqual(mq.stats([(1,1,2),(96,1,4),(191,1,-1),(287,2,3)])['ex_cluster'],3)

    def test_frontier(self):
        candles=[dict(time=i,open=100.) for i in range(10)]
        trades,pending=mq.scan(candles,{0:.1,4:.01},mq.cluster([0,2,4,8]),0,10,60,1)
        self.assertEqual([x[0] for x in trades],[0,4])
        self.assertEqual(pending,1)
        self.assertAlmostEqual(trades[0][2],-11.4)
        self.assertAlmostEqual(trades[1][2],-.0014*988.6)

    def test_journal(self):
        mq.gate()
        with (mq.HERE/'journal.csv').open() as stream:
            trades=list(csv.DictReader(stream))
        with (mq.HERE/'periods.csv').open() as stream:
            rows=list(csv.DictReader(stream))
        self.assertEqual(len(rows),16)
        for row in rows:
            vals=[float(t['net']) for t in trades if t['minutes']==row['minutes']
                  and t['cost_factor']==row['cost_factor']
                  and row['start']<=t['entry']<t['exit']<=row['end_inclusive']<'2026-12-21']
            self.assertEqual(len(vals),int(row['n']))
            self.assertAlmostEqual(sum(vals),float(row['net']),places=4)
