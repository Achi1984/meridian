import unittest
from windows142 import BAR,DAY,inspect,digest,fingerprint,attach, GATES


class WindowTest(unittest.TestCase):
    def setUp(self):
        self.bars=[dict(time=i*BAR,open=100,close=100,high=101,low=99,volume=100)
                   for i in range(110)]
        self.bars[-2].update(open=102,high=103,close=101,volume=150)
        self.state=dict(start=97*BAR,observed_until=110*BAR,next=110*BAR,
                        tail=digest(self.bars[-97:]))
        self.cache={'ICP':(self.bars,{})}

    def test_completed_bars_only(self):
        r=inspect(self.state,['ICP'],self.cache)
        self.assertEqual(r['windows'],13)
        self.assertEqual(r['counts'][GATES[-1]],1)
        self.assertEqual(r['counts'][GATES[0]],12)
        self.bars[-1].update(open=102,high=105,close=101,volume=180)
        self.assertRaises(ValueError,inspect,self.state,['ICP'],self.cache)
        self.state['tail']=fingerprint(self.bars[-97:],{})
        self.assertEqual(inspect(self.state,['ICP'],self.cache)['counts'],r['counts'])

    def test_no_assignment_to_inactive_source(self):
        rows=[dict(branch='a',entries=0,health='stale',reason='stale')]
        result=dict(rows=rows)
        attach(result,{'a':inspect(self.state,['ICP'],self.cache)})
        self.assertEqual(result['reconstructed'],0)
