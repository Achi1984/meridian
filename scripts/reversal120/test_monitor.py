import unittest
from monitor import sample,check


class Monitor(unittest.TestCase):
    def row(self,t,delta=0):
        return f'V266 {t+10} 1797800167 {t} {t} paper {75+delta} '+repr([
            ('V2','V2',1000,None,t),('V3','V3',1000,.5,t),
            ('V4','V4',1000,.3,t),('V5','V5',1000,.75,t)])

    def test_progress(self):
        self.assertEqual(check(self.row(1797843300),self.row(1797843360,2))['new_gaps'],2)

    def test_invalid(self):
        s=self.row(1797843300)
        for bad in [s.replace('V4','V2'),s.replace('paper','live'),s.replace('.75','.3'),
                    s.replace('1797843310','1797843500'),s.replace('1797800167','1797800168'),
                    s.replace('None, 1797843300','None, 1797843299')]:
            with self.assertRaises(ValueError):
                sample(bad)
        with self.assertRaises(ValueError):
            check(s,s.replace('1797843310','1797843370'))
