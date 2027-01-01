import unittest
from datetime import date
from select30 import rank, DAY, dates
from study import Gap, combine, exit_hour, filters, leg, phase, stats, simulate, BTC, ETH


class Tests(unittest.TestCase):
    def setUp(self):
        self.w = [[100]*169,[100]*169,[(k,8,.001) for k in range(-48,177,8)],[10,11]]
        self.r = dict(day='2024-01-01',weak='A',strong='B',endweak='2024-01-10',
                      endstrong='2024-01-12',dom='45',prior='44',bw='2',bs='1')

    def test_past_only(self):
        d = date(2024,1,1)
        data = {str(i)+'USDT':{d-j*DAY:(1,1,i+1) for j in range(2,9)} for i in range(31)}
        data['0USDT'][d-DAY]=(100,100,1e15)
        data['XAUUSDT']={d-j*DAY:(1,1,1e15) for j in range(2,9)}
        self.assertEqual([x[0] for x in rank(data,d)],[str(i)+'USDT' for i in range(30,0,-1)])

    def test_schedule(self):
        self.assertEqual(len(list(dates())),260)
        self.assertTrue(all(d+7*DAY<date(2026,12,1) for _,d in dates()))

    def test_phase(self):
        self.assertEqual([phase(x) for x in (-.10,0,.10)],['bear','sideways','bull'])

    def test_funding_cutoff(self):
        self.w[2] = [(-32,8,-.01),(-24,8,.03),(0,8,.04)]
        self.assertFalse(filters(self.r,self.w)['rate'])
        self.w[3]=[None,11]
        self.assertIsNone(filters(self.r,self.w)['oi'])

    def test_closed(self):
        self.w[0][31:] = [None]*138
        self.assertEqual(exit_hour(self.w,1),30)
        with self.assertRaises(Gap):
            exit_hour(self.w,12)
        with self.assertRaises(Gap):
            exit_hour(self.w,-1)

    def test_payment(self):
        x=leg(self.w,-1,168)
        self.assertAlmostEqual(x[-1][2],-.021)
        self.assertAlmostEqual(combine(x)['net'],19)
        self.assertAlmostEqual(combine(x)['stress'],17)
        self.assertAlmostEqual(combine(x,leg(self.w,1,168),.5)['net'],-2)

    def test_funding_gap(self):
        self.w[2] = [r for r in self.w[2] if r[0]!=16]
        with self.assertRaises(Gap):
            leg(self.w,-1,168)

    def test_common_weights(self):
        h,p = simulate(self.r,{k:self.w for k in ('A','B',BTC,ETH)})
        self.assertEqual(h,168)
        self.assertEqual(p['pair']['short_weight'],1/3)
        self.assertEqual(p['btc']['short_weight'],.5)
        self.assertEqual(p['short']['short_weight'],1)

    def test_dd_and_trim(self):
        st=stats([dict(path=[0,5,x],net=x,stress=x-1) for x in (2,-3,0,1,0,5)])
        self.assertEqual((st['ex5'],st['double_ex5'],st['dd']),(-3,-4,8))

    def test_snapshot(self):
        import csv
        from collections import defaultdict
        by_day = defaultdict(list)
        with open('ranking.csv') as f:
            for r in csv.DictReader(f):
                by_day[r['day']].append(r)
        self.assertEqual(len(by_day),260)
        with open('plan.csv') as f:
            for p in csv.DictReader(f):
                rows = by_day.pop(p['day'])
                self.assertEqual(len(set(x['symbol'] for x in rows)),30)
                self.assertEqual([int(x['rank']) for x in rows],list(range(1,31)))
                v = [float(x['volume']) for x in rows]
                self.assertEqual(v,sorted(v,reverse=True))
                order = sorted((float(x['change']),x['symbol']) for x in rows)
                self.assertEqual((order[0][1],order[-1][1]),(p['weak'],p['strong']))
        self.assertFalse(by_day)

    def test_funding_transition(self):
        for last in (1,3):
            self.w[2] = [(i,1,.001) for i in range(last+1)]+[(4,4,.002),(8,4,.003)]
            self.assertAlmostEqual(leg(self.w,-1,8)[-1][-1],-(last*.001+.005))
        self.w[2] = [(0,1,.001),(8,4,.001)]
        with self.assertRaises(Gap):
            leg(self.w,-1,8)
