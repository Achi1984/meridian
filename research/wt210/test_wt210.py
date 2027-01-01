import unittest,json
from check210 import load,source,select,day,value
from tape210 import contact,reduce_bar,BAR
from inventory import calendar
from pathlib import Path

class Frozen(unittest.TestCase):
    def test_calendar(self):
        dates=calendar()
        self.assertEqual(len(set(dates)),1795)
        self.assertEqual(sum(d.day==1 for d in dates),59)

    def test_timing(self):
        prints=[(0,100),(30,98.5),(1029,101),(1030,100)]
        self.assertEqual(contact(100,1,prints),(1,'sl',3))
        self.assertEqual(contact(100,1,prints[:-1]),(1,'sl',None))

    def test_direction(self):
        self.assertEqual(contact(100,-1,[(0,97.5)]),(0,'tp',None))
        self.assertEqual(contact(100,-1,[(0,101.5)]),(0,'sl',None))
        self.assertEqual(contact(100,1,[(0,102.5)]),(0,'tp',None))
        self.assertIsNone(contact(100,1,[(0,98.51),(1,102.49)]))

    def test_cutoff(self):
        r=dict(t=0,exit=0,d=1,p=100)
        self.assertNotIn('i',reduce_bar(r,[(BAR,98)]))
        self.assertEqual(reduce_bar(r,[(BAR-1,98),(BAR+999,98)])['j'],1)

    def test_reconcile(self):
        rows=list(select(source()))
        records=load()
        self.assertEqual({r['t'] for r in rows},set(records))
        for r in rows:self.assertEqual(records[r['t']]['status'],r['status'])
        self.assertAlmostEqual(value(rows),184.2535,4)
        self.assertAlmostEqual(value([r for r in rows if day(r)[:4]!='2025'],2),147.6416,4)

    def test_unknown(self):
        dates,indices=json.loads(Path('inventory.json').read_text())
        self.assertEqual([x[0] for x in dates],[str(d) for d in calendar() if d.day==1])
        self.assertTrue(all(x[1] and x[2] is None for x in dates))
        self.assertTrue(all(x[1:] == ['false',[]] for x in indices))

    def test_depth(self):
        rows=json.loads(Path('depth.json').read_text())
        self.assertEqual(len(rows),4)
        checks={x['book'][0]:x['book'] for x in load().values()}
        for r in rows:
            ms=r[0]
            if len(r)==2:
                self.assertEqual(r[1],'stale')
                self.assertIsNone(checks[ms][3])
                continue
            _,d,size,exchange,receive,levels=r
            self.assertTrue(all(0<=ms*1000-int(t)<=1000000 for t in (exchange,receive)))
            self.assertEqual(levels[0], [checks[ms][5],checks[ms][7]] if d==1 else [checks[ms][4],checks[ms][6]])
            self.assertLess(levels[0][1],size)
            self.assertGreaterEqual(sum(v for p,v in levels),size)
