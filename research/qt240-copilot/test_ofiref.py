import unittest

from ofiref import change


class TestChange(unittest.TestCase):
    def test_all_price_movements(self):
        old = (100, 5, 110, 7)
        expected = (
            (-9.0, -2.0, 2.0),
            (-6.0, 1.0, 5.0),
            (-1.0, 6.0, 10.0),
        )
        for i, bid in enumerate((99, 100, 101)):
            for j, ask in enumerate((109, 110, 111)):
                with self.subTest(bid=bid, ask=ask):
                    result = change(old, (bid, 3, ask, 4))
                    self.assertEqual(result, expected[i][j])
                    self.assertIsInstance(result, float)

    def test_unchanged_book(self):
        book = (100.0, 5.0, 110.0, 7.0)
        self.assertEqual(change(book, book), 0.0)

    def test_invalid_books_on_either_side(self):
        good = (100, 5, 110, 7)
        bad_books = [
            None, [100, 5, 110, 7], (100, 5, 110), (100, 5, 110, 7, 8),
            (100, 0, 110, 7), (100, 5, 110, -1), (0, 5, 110, 7),
            (100, 5, 0, 7), (100, 5, 100, 7), (111, 5, 110, 7),
            (float("nan"), 5, 110, 7), (100, float("inf"), 110, 7),
            (100, 5, float("-inf"), 7), (100, 5, 110, float("nan")),
            (True, 5, 110, 7), ("100", 5, 110, 7),
        ]
        for bad in bad_books:
            for old, new in ((bad, good), (good, bad)):
                with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                    change(old, new)


if __name__ == "__main__":
    unittest.main()
