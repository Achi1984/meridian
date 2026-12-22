import unittest
from signals import filters,HOUR,BAR,WARM

T = 1000*HOUR
END = T+4*HOUR


def series(overrides=None):
    rows = []
    for i in range(-WARM,4):
        o,c,v = (overrides or {}).get(i,(100,100,10))
        for j in range(4):
            rows.append(dict(time=T+i*HOUR+j*BAR,open=o,high=max(o,c)+1,
                             low=min(o,c)-1,close=c,volume=v))
    return rows


class FilterTest(unittest.TestCase):
    def test_quality_and_lag(self):
        bars = series({-1:(100,97,10),0:(100,97,9),1:(100,99.5,50),2:(100,97,10)})
        q,r,m = filters(bars,series(),T,END)
        self.assertEqual(q,{T,T+3*HOUR})
        self.assertFalse(r)
        self.assertEqual(set(m.values()),{'ranging'})

    def test_switch_and_recovery(self):
        btc = series({0:(100,95,10),1:(95,95,10),2:(95,100,10)})
        _,r,m = filters(series(),btc,T,END)
        self.assertEqual(list(m.values()),['ranging','ranging','freefall','freefall'])
        self.assertEqual(r,{T+2*HOUR,T+3*HOUR})
        # The unconfirmed reading at t+1 must leave earlier decisions intact.
        self.assertEqual(filters(series(),btc,T,T+2*HOUR),
                         filters(series(),series(),T,T+2*HOUR))

    def test_trend_direction_and_volatility(self):
        btc = series({-2:(100,98,10),-1:(98,98,10),0:(98,101.1,10),
                      1:(101.1,101.1,10),2:(101.1,104,10)})
        _,r,m = filters(series(),btc,T,END)
        self.assertEqual(r,{T,T+HOUR})
        self.assertEqual(set(m.values()),{'calm'})
        noisy = series({-3:(100,105,10),-2:(105,100,10)})
        self.assertEqual(filters(series(),noisy,T,END)[2][T],'nervous')

    def test_bad_grid(self):
        self.assertRaises(ValueError,filters,series()[1:],series(),T,END)
        self.assertRaises(ValueError,filters,series(),series()[:-1],T,END)
        self.assertRaises(ValueError,filters,series(),series(),T+1,END)
