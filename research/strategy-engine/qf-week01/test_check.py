import unittest
import check as c


class Week(unittest.TestCase):
    def setUp(self):
        self.a = c.json.loads(c.Path('snapshot.json').read_text())

    def test_calendar(self):
        result = c.verify(self.a)
        self.assertEqual(result['clock_checks'], 162)
        self.assertEqual(result['journal_complete_with_short_book_window'], 16)
        self.assertEqual(result['historical_releases'], 5)

    def test_missing(self):
        for arm in c.ARMS:
            marks = self.a['marks'].copy()
            del marks[arm]
            with self.assertRaises(ValueError):
                c.journal(self.a['begin'], self.a['end'], marks)

    def test_cutoff(self):
        self.a['cutoff'] += 1
        with self.assertRaises(ValueError):
            c.verify(self.a)

    def test_unreleased(self):
        self.a['clocks'][0][1].append(None)
        with self.assertRaises(ValueError):
            c.verify(self.a)

    def test_tie(self):
        self.a['clocks'][0][3] = self.a['clocks'][0][2]
        with self.assertRaises(ValueError):
            c.verify(self.a)
