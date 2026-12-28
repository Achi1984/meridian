import unittest
from morning import *
class Morning(unittest.TestCase):
    def test_totals(self):
        a=run()
        self.assertEqual(a['totals']['closed'],73)
        self.assertEqual(a['totals']['opened'],5)
        self.assertFalse(a['release'])
    def test_cost(self):
        a=get('wld.json')
        a['accounts']['baseline']['ledger'][0]['fees']+=1
        with self.assertRaises(ValueError):wld(a)
    def test_clock(self):
        a=get('wld.json')
        self.assertEqual(wld(a)['late_closed'],18)
        a['accounts']['baseline']['position']['signal_observed_ms']=1798758000000
        with self.assertRaises(ValueError):wld(a)
    def test_demo_difference(self):
        with self.assertRaises(ValueError):demo(get('demo.json'),get('trades.json'))
    def test_marks(self):
        a=next(x for x in get('report.json')['accounts'] if x['family']=='mr')
        b=get(a['branch']+'.json')
        next(iter(b['positions'].values()))['funding']+=1
        with self.assertRaises(ValueError):mr(a,b)
    def test_duplicate(self):
        a=next(x for x in get('report.json')['accounts'] if x['family']=='maker')
        events=[e for f in (root/'raw85/events').glob('*.json') for e in get('events/'+f.name)]
        with self.assertRaises(ValueError):settle({'closed':22},a,events+[next(e for e in events if e['action']=='exit')])
    def test_gap(self):
        with self.assertRaises(ValueError):stamp(1798758000000)
