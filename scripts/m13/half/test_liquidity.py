import unittest
import pandas as pd
from liquidity import coverage


class Check(unittest.TestCase):
    def test_unknown_and_boundary(self):
        frame=pd.DataFrame(dict(status=['confirmed']*4+['denied'],
                          amount=[10]*5,prior_quote=[10000,9999,0,None,100000]))
        self.assertEqual(coverage(frame),(2,1))
