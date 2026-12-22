import unittest
from launch132 import observe
from engine132 import initial,DAY

def sample(d,held):
    return {'ETH':100},{c:.0001 for c in held},[(-2,'ETH',1)],'bull',dict(cutoff=d-DAY,phase='bull')

class Launch(unittest.TestCase):
    def test_start_replay(self):
        for v in ['switch','bull']:
            s=initial(v,100*DAY)
            s,e=observe(s,99*DAY+999999,sample)
            self.assertFalse(e)
            self.assertFalse(s['positions'])
            s,e=observe(s,100*DAY+999999,sample)
            self.assertEqual(len(s['positions']),1)
            self.assertEqual(observe(s,100*DAY+1999999,sample),(s,[]))
            s,e=observe(s,114*DAY+14400000,sample)
            self.assertEqual(s['closed'],1)
            self.assertEqual(s['missed'],14)
            self.assertFalse(s['positions'])
            self.assertAlmostEqual(s['net'],-.1-14*.005)
