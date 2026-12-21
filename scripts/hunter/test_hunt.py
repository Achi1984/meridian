import unittest
from hunt import BAR, DAY, signal, study, summarize


def fixture():
    bars = [dict(time=i*BAR,open=100,close=100,volume=1) for i in range(60*96)]
    return dict(bars=bars, rates={str(i*DAY//3):.001 for i in range(180)})


class TestStudy(unittest.TestCase):
    def test_no_future(self):
        bars = fixture()['bars']
        bars[99]['close'] = 101
        before = signal(bars[:100],100)
        bars[100]['volume'] = 9999
        self.assertEqual(signal(bars,100),before)
        self.assertEqual(before['ratio'],1)

    def test_cost_and_funding(self):
        data = fixture()
        data['bars'][123]['close'] = 102
        trend, reverse = study(data)
        self.assertAlmostEqual(trend['net'],-2.4)
        self.assertAlmostEqual(reverse['net'],-.4)
        self.assertAlmostEqual(trend['stress'],-3.8)
        self.assertEqual(trend['end'],128*BAR)

    def test_cut(self):
        data = fixture()
        data['bars'][42*96-5]['close'] = 103
        self.assertEqual(study(data),[])

    def test_quality(self):
        for k in ('time','open','close','volume'):
            data = fixture()
            data['bars'][150][k] = 0
            with self.assertRaises(ValueError):
                study(data)
        data = fixture()
        data['rates'].pop('0')
        with self.assertRaises(ValueError):
            study(data)

    def test_low(self):
        data = fixture()
        data['bars'][99]['close'] = 99
        for b in data['bars'][96:100]:
            b['volume'] = .49
        rows = summarize(study(data))
        self.assertEqual({r['volume'] for r in rows},{'low','all'})
