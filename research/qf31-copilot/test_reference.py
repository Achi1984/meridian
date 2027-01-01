import unittest
from decimal import Decimal as D

from reference import allocate, factor_at, stress_net, variance_at


class SyntheticReferenceTest(unittest.TestCase):
    def test_ewma_requires_completed_and_previously_reported_closures(self):
        closures = [
            {"id": "a", "arm": "A", "exit": 2, "reported": 6,
             "nominal": D(500), "net": D(-20)},
            {"id": "b", "arm": "A", "exit": 8, "reported": 8,
             "nominal": D(500), "net": D(10)},
            {"id": "c", "arm": "B", "exit": 1, "reported": 1,
             "nominal": D(100), "net": D(-10)},
        ]
        self.assertEqual(variance_at(closures, "A", 5, "reported"), D("0.0001"))
        self.assertEqual(variance_at(closures, "A", 6, "reported"), D("0.0001"))
        self.assertEqual(factor_at(closures, "A", 6, "reported"), D(1))
        self.assertEqual(variance_at(closures, "A", 7, "reported"), D("0.000190"))
        self.assertAlmostEqual(float(factor_at(closures, "A", 7, "reported")), 0.7254762501100116)
        self.assertEqual(variance_at(closures, "A", 8, "reported"), D("0.000190"))
        self.assertEqual(variance_at(closures, "A", 9, "reported"), D("0.00020260"))
        self.assertLess(factor_at(closures, "B", 5, "reported"), D(1))
        self.assertEqual(factor_at([], "B", 5, "reported"), D(1))

    def test_delayed_out_of_order_report_changes_ordering_convention(self):
        closures = [
            {"id": "1", "arm": "A", "exit": 1, "reported": 2,
             "nominal": D(100), "net": D(2)},
            {"id": "2", "arm": "A", "exit": 2, "reported": 5,
             "nominal": D(100), "net": D(-3)},
            {"id": "3", "arm": "A", "exit": 3, "reported": 3,
             "nominal": D(100), "net": D(1)},
        ]
        self.assertEqual(variance_at(closures, "A", 4, "reported"), D("0.00011692"))
        self.assertEqual(variance_at(closures, "A", 6, "exit"), D("0.0001610248"))
        self.assertEqual(variance_at(closures, "A", 6, "reported"), D("0.0001639048"))

    def test_proportional_concurrent_entries_release_and_no_top_up(self):
        requests = [
            {"id": "a0", "entry": 0, "exit": 4, "nominal": D(600)},
            {"id": "b0", "entry": 0, "exit": 3, "nominal": D(600)},
            {"id": "a1", "entry": 3, "exit": 6, "nominal": D(600)},
            {"id": "b1", "entry": 3, "exit": 6, "nominal": D(600)},
            {"id": "c0", "entry": 4, "exit": 8, "nominal": D(600)},
            {"id": "a2", "entry": 5, "exit": 9, "nominal": D(600)},
            {"id": "a3", "entry": 6, "exit": 10, "nominal": D(400)},
            {"id": "a4", "entry": 7, "exit": 12, "nominal": D(400)},
            {"id": "b2", "entry": 8, "exit": 11, "nominal": D(600)},
        ]
        allocations, occupancy = allocate(requests)
        self.assertEqual(allocations, {
            "a0": D(500), "b0": D(500), "a1": D(250), "b1": D(250),
            "c0": D(500), "a2": D(0), "a3": D(400), "a4": D(100),
            "b2": D(500),
        })
        self.assertEqual(occupancy, {
            0: D(1000), 3: D(1000), 4: D(1000), 5: D(1000),
            6: D(900), 7: D(1000), 8: D(1000),
        })
        self.assertEqual(allocate(list(reversed(requests))), (allocations, occupancy))

    def test_combined_scales_requests_before_proportional_limit(self):
        closures = [{"id": "a", "arm": "A", "exit": 2, "reported": 6,
                     "nominal": D(500), "net": D(-20)}]
        factor = factor_at(closures, "A", 7, "reported")
        requests = [
            {"id": "old", "entry": 0, "exit": 9, "nominal": D(600)},
            {"id": "a", "entry": 7, "exit": 10, "nominal": D(500) * factor},
            {"id": "b", "entry": 7, "exit": 10, "nominal": D(300)},
        ]
        result, occupancy = allocate(requests)
        self.assertAlmostEqual(float(result["a"]), 218.9330061703629)
        self.assertAlmostEqual(float(result["b"]), 181.0669938296371)
        self.assertEqual(result["old"], D(600))
        self.assertEqual(occupancy[7], D(1000))

        original, _ = allocate([
            dict(request, nominal=D(500)) if request["id"] == "a" else request
            for request in requests
        ], limit=D(10000))
        limited, _ = allocate([
            dict(request, nominal=D(500)) if request["id"] == "a" else request
            for request in requests
        ])
        ewma, _ = allocate(requests, limit=D(10000))
        self.assertEqual((original["a"], original["b"]), (D(500), D(300)))
        self.assertEqual((limited["a"], limited["b"]), (D(250), D(150)))
        self.assertAlmostEqual(float(ewma["a"]), 362.7381250550058)
        self.assertEqual(ewma["b"], D(300))

    def test_zero_request_does_not_divide_by_zero(self):
        result, occupancy = allocate([
            {"id": "zero", "entry": 0, "exit": 1, "nominal": D(0)},
        ])
        self.assertEqual(result["zero"], D(0))
        self.assertEqual(occupancy[0], D(0))

    def test_stress_adds_costs_to_net(self):
        self.assertEqual(stress_net(D(-20), D(2), D(1), D("-0.5")), D(-23))
        self.assertEqual(stress_net(D(-20), D(2), D(1), D("0.5")), D("-23.5"))

    def test_rejects_invalid_synthetic_inputs(self):
        closure = {"id": "a", "arm": "A", "exit": 5, "reported": 4,
                   "nominal": D(500), "net": D(-20)}
        with self.assertRaises(ValueError):
            variance_at([closure], "A", 6, "reported")
        request = {"id": "a", "entry": 0, "exit": 1, "nominal": D(100)}
        with self.assertRaises(ValueError):
            allocate([request, request])
        with self.assertRaises(ValueError):
            allocate([dict(request, exit=0)])


if __name__ == "__main__":
    unittest.main()
