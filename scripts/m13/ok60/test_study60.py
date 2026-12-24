import unittest
import numpy as np
from study60 import stop,half,funding,universe,read,entry
from independent.reference import exit_short

class Audit(unittest.TestCase):
    def test_calendar(self):
        rows=universe()
        self.assertEqual(len(set(r['inst'] for r in rows)),704)
        self.assertEqual(sum(r['status']=='flat' for r in rows),93)
        self.assertTrue(all(str(r['day'])<='2026-11-25' for r in rows if r['status'] in ('flat','directional')))
        self.assertEqual(entry('2024-12-31T23:55:00-03:00'),'2025-01-08')

    def test_gap(self):
        a=np.full((7201,2),100.)
        a[75,1]=110
        a[76,:]=121
        self.assertEqual(stop(a),(76,121,'stop'))
        self.assertEqual(stop(a),exit_short(a[:-1],100.))

    def test_delayed(self):
        f=np.array([0,-.004,-.005,0.,0.])
        self.assertEqual(half(f,4),3)
        self.assertIsNone(half(f,3))

    def test_proxy(self):
        a=np.ones((7201,4))
        r={'rates':{str(i):.001 for i in range(0,7201,480)}}
        r['offset']=dict.fromkeys(r['rates'],0)
        a[479,2]=2
        a[480,2]=20
        self.assertAlmostEqual(funding(a,r)[-1],.016)
        del r['rates']['480']
        self.assertIsNone(funding(a,r))

    def test_seconds(self):
        a=np.ones((7201,4))
        rates={str(i):0. for i in range(0,7201,480)}
        rates.update({'0':.001,'480':-.01,'7200':.02})
        flow=funding(a,{'rates':rates,'offset':dict.fromkeys(rates,9000)})
        self.assertEqual(flow[0],0.)
        self.assertEqual(flow[480],.001)
        self.assertAlmostEqual(flow[-1],-.009)
        self.assertEqual(half(flow,7200,{'480':9000}),481)
        self.assertIsNone(half(flow,481,{'480':9000}))

    def test_no_promotion(self):
        self.assertEqual(len(read('family.csv')),100)
        self.assertTrue(all(r['approved']=='False' for r in read('results.csv')))
        for r in read('events.csv'):
            if r['eligible']=='1':
                self.assertEqual(entry(r['announced']),r['day'])
                self.assertEqual(entry(r['first_in_archive']),r['day'])
                self.assertLessEqual(abs(float(r['btc'])),5)
