import csv
from pathlib import Path
import unittest
from portfolio import calendar,compare


def rows(name):
    with Path(__file__).with_name(name+'235.csv').open() as f:
        return list(csv.DictReader(f))


class Check(unittest.TestCase):
    def setUp(self):
        self.days = calendar('2022-01-03','2022-02-14')
        self.x = [(1641168000000+604800000*i,-i-1) for i in range(6)]

    def test_calendar(self):
        self.assertEqual(calendar('2023-01-01','2023-01-03'),[(2022,52),(2023,1)])

    def test_same_exit(self):
        y = [(t,-v) for t,v in self.x]
        r = compare(self.x,y,self.x,self.days)
        self.assertEqual((r['dd_pct'],r['no5'],r['contribution'],r['contribution_no5']),(0,0,21,1))

    def test_insufficient(self):
        r = compare(self.x[:1],self.x[:3],self.x,self.days)
        self.assertIsNone(r['no5'])
        with self.assertRaises(ValueError):
            compare(self.x,[],self.x,self.days)

    def test_rebuild(self):
        def key(x):
            return (x.get('venue',x.get('era')),x['bp'],x['base'],x['extra'])
        full = {key(x):x for x in rows('windows') if x['period'] in ('2022-23','2024-26')}
        compact = rows('portfolio')
        self.assertEqual(len(full),48)
        self.assertEqual(set(map(key,compact)),set(full))
        for x in compact:
            for a,b in [('net','net'),('dd_pct','closed_dd'),('no5','ex5'),('no5fullbase','ex_own')]:
                self.assertAlmostEqual(float(x[a]),float(full[key(x)][b]),delta=.00005)

    def test_gates(self):
        self.assertEqual(len(rows('gates')),8)
        self.assertEqual(len(rows('windows')),112)
        for x in rows('gates'):
            group = [w for w in rows('windows') if (w['base'],w['extra'])==(x['base'],x['extra'])]
            self.assertEqual(len(group),14)
            for name in ['algo','rotation','own','atr']:
                self.assertEqual(int(x[name]),sum(w['pass_'+name]=='True' for w in group))
            self.assertEqual(x['accepted']=='True',all(int(x[n])==14 for n in ('algo','rotation','own','atr')))
