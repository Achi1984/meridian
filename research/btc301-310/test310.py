from trend310 import features,np
import unittest

class TestTrend(unittest.TestCase):
    def test_mirror(self):
        p=np.arange(1.,22.)
        a,b,c=features(p,1)
        self.assertEqual(features(p,-1),(a,-b,-c))
        self.assertLess(c,0)
    def test_invalid(self):
        for x in [np.ones(21),np.zeros(21),np.arange(1,21),[1.]*20+[np.nan]]:
            with self.assertRaises(ValueError):
                features(x,1)
    def test_scale(self):
        p=np.arange(100.,121.)
        np.testing.assert_allclose(features(p,1),features(p*5,1))
