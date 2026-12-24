import unittest
from paper import compare
from skeptic import check,weeks,scaled,metrics
class Validation(unittest.TestCase):
    def setUp(self):
        self.x=dict(venue='X',version='test',symbol='A',side='short',signal_id='ABC',
            signal_time='2026-01-01T00:00Z',window_end='2026-01-06T00:00Z',entry_time='2026-01-01T00:01Z',
            entry=100,amount=50,fees=.1,funding=.05,net=3)
    def test_fill(self):
        r=compare([self.x],[dict(self.x,entry=99,entry_time='2026-01-01T01:02+01:00')])
        self.assertAlmostEqual(r['deltas'][0]['adverse_bp'],100)
        self.assertEqual(r['deltas'][0]['fill_delay_seconds'],60)
    def test_open(self):
        self.assertEqual(compare([],[])['status'],'open')
        for f in ('symbol','venue','version','signal_id'):
            self.assertEqual(compare([self.x],[dict(self.x,**{f:'different'})])['matched'],0)
    def test_bad(self):
        for r in ([self.x,self.x],[dict(self.x,entry_time='2027-01-01T00:00Z')],[dict(self.x,fees=float('nan'))]):
            with self.assertRaises(ValueError): compare([self.x],r)
    def test_weeks(self):
        self.assertEqual(metrics([-2,0,3])['ex5'],-2)
        with self.assertRaises(ValueError): weeks([dict(day='2027-01-01',coin='A',net=1)])
        self.assertEqual(scaled([dict(net=-4,planned=5)])[0]['net'],-2)
    def test_archive(self): self.assertTrue(check())
