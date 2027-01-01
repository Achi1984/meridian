from unittest import TestCase
from months270 import grouped,interval_rows,check_ledger,H,ORIGIN,START,BAR,DAY

class Months(TestCase):
    def test_calendar(self):
        rows=list(interval_rows({},START,START+61*DAY))
        self.assertEqual(len(rows),1464)
        self.assertFalse(list(grouped(rows)))

    def test_gap(self):
        known=['a'*64,[]]
        source={'0':known,'1':known,'3':known}
        rows=list(interval_rows(source,START,START+4*H))
        self.assertEqual([len(x) for x in grouped(rows)],[2,1])
        self.assertEqual(rows[2][3],'absent')
        with self.assertRaises(ValueError):
            list(interval_rows({'0':['b'*64,[[START,START,START+H,1]]]},START,START+H))

    def test_month_transition(self):
        # Independent long candidates immediately before and after month-end.
        edge=(START+31*DAY-ORIGIN)//BAR
        bars=[[100,100,100,100,10,9] for i in range(edge+20)]
        btc=[b[:] for b in bars]
        groups={}
        oi={}
        for k in [edge-3,edge,edge+3]:
            groups[k]=[(1,1),(2,1),(3,1)]
            bars[k+1][5]=5
            oi[k],oi[k+1]=20,19
            btc[k+1][3]=101
        bars[edge+2][1]=103
        bars[edge+5][1]=103
        data=dict(bars=bars,btc=btc,oi=oi,rates={},gaps=[])
        counts,path,all_rows=check_ledger(groups,data)
        self.assertEqual(counts['confirmed'],3)
        self.assertEqual(path,[all_rows[0],all_rows[2]])
