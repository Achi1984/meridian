"""Synthetic, independent checks of the offline residual reference."""

import unittest

from resid_ref import residual


class ResidualTests(unittest.TestCase):
    def test_covariance_is_centered_and_hour_is_out_of_sample(self):
        self.assertAlmostEqual(residual([3., 5., 7.], [1., 2., 3.], .07, .02), .03)
        self.assertAlmostEqual(residual([3., 5., 7.], [1., 2., 3.], .07, -.02), .11)

    def test_negative_and_zero_beta(self):
        self.assertAlmostEqual(residual([7., 5., 3.], [1., 2., 3.], .03, .02), .07)
        self.assertAlmostEqual(residual([4., 4.], [1., 2.], .03, .02), .03)

    def test_small_nonzero_variance(self):
        self.assertAlmostEqual(residual([0., 2e-200], [0., 1e-200], .03, .01), .01)

    def test_invalid_inputs(self):
        cases = [
            ([], [], 0., 0.),
            ([1.], [1.], 0., 0.),
            ([1., 2.], [1.], 0., 0.),
            ([1., 2.], [3., 3.], 0., 0.),
            ((1., 2.), [1., 2.], 0., 0.),
            ([1., "2"], [1., 2.], 0., 0.),
            ([1., 2.], [1., float("nan")], 0., 0.),
            ([1., float("inf")], [1., 2.], 0., 0.),
            ([1., 2.], [1., 2.], float("-inf"), 0.),
            ([1., 2.], [1., 2.], 0., None),
            ([1., True], [1., 2.], 0., 0.),
            ([1., 2.], [1., 2.], 10**1000, 0.),
            ([0., 1e308], [0., 1e-308], 0., 1e308),
        ]
        for args in cases:
            with self.subTest(args=args), self.assertRaises(ValueError):
                residual(*args)


if __name__ == "__main__":
    unittest.main()
