from unittest import TestCase
from flow_lab import accept
from test_maker import batch,market
from test_maker_volume import vol
class Flow(TestCase):
    def test_sides(self):
        for d in (1,-1):
            h=[vol(batch(t),2)[0] for t in range(1,301)]+[market(301,direction=d,volume=500)[0]]
            self.assertTrue(accept(h,d,1,1))
            self.assertFalse(accept(h,-d,1,1))
            self.assertFalse(accept(h[1:],d,1,1))
    def test_quiet(self):
        h=[vol(batch(t),10 if t<=241 else 7)[0] for t in range(1,302)]
        self.assertFalse(accept(h,1,1,0))
        self.assertFalse(accept(h,1,0,1))
