import unittest
from liquidity import legs, prior, share


class Activity(unittest.TestCase):
    def test_strictly_prior(self):
        bars = {str(m):[1,2,1,1,1] for m in range(-60,0)}
        bars['0'] = [1,2,1,99,99]
        self.assertEqual(prior(bars,0,60),(60,60,60))
        bars['-2'][4] = None
        self.assertEqual(prior(bars,0,60),(60,60,None))
        del bars['-2']
        self.assertEqual(prior(bars,0,60),(None,None,None))
        self.assertIsNone(share(1,0))
        self.assertIsNone(share(1,None))
        self.assertEqual(share(1,100),1.)

    def test_leg_sizes(self):
        bars = {'0':[100], '4':[90], '7':[120], '8':[101]}
        f = dict(minutes='8',partial='4.0',amount='100',reason='stop')
        self.assertEqual(list(legs(f,bars)),[('entry',0,100),('partial',4,45),('exit',8,60)])
        f['partial']=''
        self.assertEqual(list(legs(f,bars))[-1],('exit',8,120))
        f['partial']='8'
        with self.assertRaises(ValueError):
            list(legs(f,bars))
