import unittest
from diagnose import describe,liquidity


def row(net,year='2022',volume=20,amount=1000):
    return dict(year=year,week=year+'-08',basket='old',turnover=volume,amihud=0.1,
                amount=amount,gross=net+1.5,fees=2,funding=-.5,net=net)


class DiagnosticTest(unittest.TestCase):
    def test_notional(self):
        rows=[row(10,amount=500),row(-36),row(3,amount=0)]
        self.assertEqual(describe(rows,False)['net'],-23)
        booked=describe(rows,True)
        self.assertEqual(booked['net'],-31)
        self.assertEqual(booked['loss30'],1)
        self.assertEqual(booked['fees'],3)
        self.assertEqual(booked['funding'],-.75)

    def test_concentration(self):
        stats=describe([row(v) for v in (1,1,1,1,1,5,-2)],True)
        self.assertEqual(stats['top5_win_pct'],90)
        self.assertEqual(stats['ex5_wins'],-1)
        self.assertIsNone(stats['ex5_weeks'])

    def test_frozen_median(self):
        data=[row(1,volume=v) for v in (10,30)]+[row(1,'2023',20),row(-3,'2024',5000000)]
        stats=[x for x in liquidity(data) if x['metric']=='turnover' and x['period']=='2023-24'
               and x['method']=='signal']
        self.assertEqual([x['median_2022'] for x in stats],[20,20])
        self.assertEqual([x['net'] for x in stats],[1,-3])
