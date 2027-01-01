import unittest
from exits import exit_parts


def run(rows, d=1, adaptive=True):
    bars = [(*row, 20, 10) for row in rows]
    return exit_parts(bars, 0, len(bars), d, 99.5, 100.5, adaptive)


class TestParts(unittest.TestCase):
    def test_initial_collision_and_gap(self):
        for active in (True, False):
            self.assertEqual(run([(100,103,98,101)], adaptive=active),
                             [(0,1,98.5,'sl')])
            self.assertEqual(run([(100,100,99,99),(97,104,96,98)], adaptive=active),
                             [(1,1,97,'gap')])

    def test_no_same_bar_exit(self):
        rows = [(100,102,99.9,101.5)]
        self.assertEqual(run(rows), [(0,1,101.5,'end')])
        rows.append((101.6,103,99.9,101))
        self.assertEqual(run(rows), [(1,.5,101.6,'half'), (1,.5,100,'be')])
        self.assertEqual(run(rows, adaptive=False)[0][-1], 'tp')

    def test_short_half_and_gap_back(self):
        rows = [(100,100.1,98.4,98.5),(100.4,101,99,100)]
        self.assertEqual(run(rows,-1), [(1,.5,100.4,'half'), (1,.5,100.4,'be_gap')])

    def test_return_and_touch(self):
        rows = [(100,101,99,100.5),(100.4,101,100,100.6),(100.9,104,99,102)]
        self.assertEqual(run(rows,-1), [(2,1,100.9,'invalid')])
        self.assertEqual(run([(100,100,99,99.4),(99.3,100,98,99)]),
                         [(1,1,99.3,'invalid')])

    def test_one_half_only(self):
        rows = [(100,102,99,102),(101.8,102,101,102),(102,102.2,101,101.1)]
        self.assertEqual(run(rows), [(1,.5,101.8,'half'), (2,.5,101.1,'end')])


if __name__ == '__main__':
    unittest.main()
