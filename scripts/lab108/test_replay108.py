from collections import defaultdict
from copy import deepcopy
from unittest import TestCase
from replay108 import BAR, prepare, select, correlations, simulate
from sim102 import preprocess, simulate as baseline


def sample():
    bars=[dict(time=k*BAR,open=100.,close=100.,high=100.,low=100.,volume=1.,quote=200000.)
          for k in range(132)]
    bars[96].update(open=101.,high=103.,volume=2.)
    bars[97].update(low=99.)
    return dict(bars=bars,rates={97*BAR:.01,129*BAR:.001,130*BAR:.02},gaps=[])


class Replay(TestCase):
    def setUp(self):
        self.items={'A':sample()}

    def run_model(self,execution='taker',volume=False,trail=False,end=132):
        s=defaultdict(list)
        data={c:prepare(c,item,s,0) for c,item in self.items.items()}
        return simulate(data,s,correlations(data),97,end,execution,volume,trail)

    def test_baseline(self):
        for mode in ('taker','maker','queue'):
            for end in (129,132):
                before=baseline(preprocess(self.items),97,end,['A'],.65,mode)
                after=self.run_model(mode,end=end)
                for k in before.keys() & after.keys():
                    self.assertAlmostEqual(after[k],before[k])

    def test_trigger_next_open(self):
        bars=self.items['A']['bars']
        bars[98].update(high=106,close=104)
        bars[99].update(high=103,close=102)
        bars[100].update(open=99,low=98)
        x=self.run_model(trail=True)
        self.assertEqual(x['early'],1)
        self.assertAlmostEqual(x['net'],-10-1.99*.7)
        self.assertEqual(self.run_model()['early'],0)

    def test_volume_on_completed_history(self):
        b=self.items['A']['bars']
        b[97]['quote']=1.
        self.assertEqual(self.run_model(volume=True)['fills'],1)
        b[96]['quote']=99999.
        self.assertEqual(self.run_model(volume=True)['volume_blocked'],1)
        self.assertEqual(self.run_model()['fills'],1)
        b[96]['quote']=100000.
        for x in b[:96]:
            x['quote']=100000.
        self.assertEqual(self.run_model(volume=True)['volume_blocked'],1)

    def test_gaps(self):
        self.items['A']['gaps']=[101*BAR]
        self.assertEqual(self.run_model()['excluded'],1)
        self.items['A']['gaps']=[]
        self.items['A']['bars'][110]=None
        self.assertEqual(self.run_model()['excluded'],1)
        self.items['A']['bars'][90]=None
        self.assertEqual(self.run_model()['signals'],0)

    def test_rotation(self):
        a,b=(-4,'A',True),(-2,'B',True)
        s=select({99:[a,b],100:[a,b]},[(97,100,['B']),(100,102,['A'])])
        self.assertEqual(s,{99:[b],100:[a]})

    def test_correlated_order_reserves(self):
        self.items['B']=deepcopy(self.items['A'])
        self.items['A']['bars'][97].update(low=100.)
        result=self.run_model('maker')
        self.assertEqual((result['fills'],result['corr_blocked']),(0,1))
