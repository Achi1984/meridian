from unittest import TestCase
from study import arm, net, metrics, load, D, Path


class Checks(TestCase):
    def test_equal(self):
        self.assertIsNone(arm(100000,100000))

    def test_arrival(self):
        self.assertEqual(arm(99999,100000),'full')

    def test_multi(self):
        self.assertEqual(arm(99999,150001),'half')

    def test_down(self):
        self.assertIsNone(arm(200001,99999))

    def test_both_fees(self):
        self.assertEqual(net(100,110,11),D('97.69'))

    def test_peak(self):
        self.assertEqual(metrics([-2,4,-3,-5,2])[-1],8)

    def test_input(self):
        self.assertEqual(len(load(Path('daily.csv'))),1126)
        with self.assertRaises(ValueError):
            load(Path('study.py'))
