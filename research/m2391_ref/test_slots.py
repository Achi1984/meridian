import unittest

from research.m2391_ref.slots import select


class SlotSelectionTests(unittest.TestCase):
    def test_empty_and_capacity(self):
        self.assertEqual(select([], 1), [])
        rows = [(1, 5, "A"), (2, 6, "B"), (3, 7, "C")]
        self.assertEqual(select(rows, 1), [0])
        self.assertEqual(select(rows, 2), [0, 1])
        self.assertEqual(select(rows, 3), [0, 1, 2])

    def test_exits_free_slots_and_symbols_before_entry(self):
        rows = [(1, 3, "A"), (2, 4, "B"), (3, 5, "A"), (4, 6, "C")]
        self.assertEqual(select(rows, 2), [0, 1, 2, 3])

    def test_equal_entries_keep_input_order_and_rejected_rows_do_not_block(self):
        rows = [(1, 3, "A"), (1, 2, "A"), (1, 2, "B"), (2, 4, "B")]
        self.assertEqual(select(rows, 2), [0, 2, 3])
        self.assertEqual(select(rows, 1), [0])

    def test_active_symbol_is_rejected_with_free_capacity_until_exit(self):
        rows = [(1, 5, "A"), (2, 6, "A"), (5, 7, "A")]
        self.assertEqual(select(rows, 3), [0, 2])

    def test_release_all_expired_positions_in_exit_order(self):
        rows = [(1, 6, "A"), (2, 4, "B"), (3, 5, "C"), (6, 8, "B")]
        self.assertEqual(select(rows, 3), [0, 1, 2, 3])

    def test_invalid_limit(self):
        for limit in (0, -1, True, False, 1.0, "1", None):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                select([], limit)

    def test_invalid_rows(self):
        invalid = (
            None, (), iter([]), [None], [[1, 2, "A"]], [(1, 2)],
            [(1, 2, "A", "B")], [(0, 2, "A")], [(-1, 2, "A")],
            [(1, 1, "A")], [(2, 1, "A")], [(True, 2, "A")],
            [(1, True, "A")], [(1.0, 2, "A")], [(1, 2.0, "A")],
            [(1, 2, "")], [(1, 2, None)], [(2, 4, "A"), (1, 3, "B")],
        )
        for rows in invalid:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                select(rows, 1)

    def test_invalid_rejected_row_is_still_validated(self):
        with self.assertRaises(ValueError):
            select([(1, 10, "A"), (2, 2, "B")], 1)


if __name__ == "__main__":
    unittest.main()
