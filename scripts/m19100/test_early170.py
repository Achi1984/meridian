import unittest
from history import LOCK
from early170 import FIRST,DAY,Q,M,checkpoint,reference


class Early(unittest.TestCase):
    def test_exact_prior_days(self):
        t=FIRST+28*DAY
        market={stamp:(1.,1.) for stamp in range(FIRST,t,Q)}
        market[t-Q]=(1.,2.)
        market[t+120*M-Q]=(1.,3.)
        market[t]=(1.,.1)
        self.assertEqual(reference(t,[market,market]),('bull',True))
        market[t+120*M-Q]=(1.,2.)
        self.assertEqual(reference(t,[market,market]),('bull',False))

    def test_missing_benchmark(self):
        with self.assertRaises(ValueError):
            reference(FIRST+28*DAY,[{},{}])

    def test_closed_pressure_and_shape(self):
        bars=[dict(time=FIRST+j*Q,open=1,high=2,low=1,close=2) if j<8 else
              dict(time=FIRST+j*Q,open=1.6,high=1.9,low=1.6,close=1.8) for j in range(16)]
        data=dict(close=[1.]*239+[2.,.1],buy=[8.]*210+[6.]*30+[0.],volume=[10.]*241)
        r=checkpoint(FIRST+240*M,bars,data)
        self.assertTrue(r['fade'] and r['strong'] and r['p'])
        self.assertEqual((r['prior_share'],r['recent_share']),(.8,.6))

    def test_lock(self):
        with self.assertRaises(ValueError):
            reference(LOCK,[])
        with self.assertRaises(ValueError):
            checkpoint(LOCK,[],{})

    def test_zero_volume_blocked(self):
        bars=[dict(time=FIRST+j*Q,open=1,high=2,low=1,close=2) for j in range(16)]
        data=dict(close=[1.]*240,buy=[0.]*240,volume=[0.]*240)
        with self.assertRaises(ValueError):
            checkpoint(FIRST+240*M,bars,data)
