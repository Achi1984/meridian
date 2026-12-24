import unittest
from unittest.mock import patch
import collect


class BookTest(unittest.TestCase):
    def setUp(self):
        self.t = collect.CUTOFF - 200000
        self.data = dict(update=self.t, asks=[[2, 1],[3, 5]], bids=[[1, 4],[0.9, 1]])

    def test_both(self):
        response = dict(code='00000', data=dict(self.data, ts=str(self.t)))
        self.assertEqual(collect.validate('gate', self.data, self.t+60000),
                         collect.validate('bitget', response, self.t+60000))

    def test_bad(self):
        for changes in (dict(update=self.t-60001), dict(update=self.t+1),
                        dict(asks=[]), dict(bids=[[4,1],[1,1]]),
                        dict(bids=[[1,1],[1,1]]), dict(asks=[[2,'nan'],[3,1]])):
            with self.assertRaises(ValueError):
                collect.validate('gate', dict(self.data, **changes), self.t)

    def test_cutoff(self):
        with patch.object(collect, 'now', return_value=collect.CUTOFF), patch.object(collect,'urlopen') as op:
            self.assertEqual(collect.sample('gate','ENA')['status'], 'reserved')
            op.assert_not_called()
        with self.assertRaises(ValueError):
            collect.validate('gate', dict(self.data, update=collect.CUTOFF), collect.CUTOFF)
