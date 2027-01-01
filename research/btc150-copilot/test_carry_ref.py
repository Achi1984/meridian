import unittest

from carry_ref import carry


class CarryReferenceTests(unittest.TestCase):
    def test_sums_rows_after_start_through_end(self):
        rows = [
            (1000, 100.0, 0.01),
            (2000, 200.0, 0.02),
            (3000, 300.0, -0.01),
            (4000, 400.0, 0.01),
        ]

        self.assertAlmostEqual(carry(1000, 3000, rows), 1.0)

    def test_rejects_duplicate_timestamps(self):
        rows = [(1000, 100.0, 0.01), (1000, 200.0, 0.02)]

        with self.assertRaisesRegex(ValueError, "duplicate funding timestamp"):
            carry(2000, 3000, rows)

    def test_empty_rows_return_zero(self):
        self.assertEqual(carry(1000, 3000, []), 0)


if __name__ == "__main__":
    unittest.main()
