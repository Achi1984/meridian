import unittest

from reference import reservations


def entry(arm, start, received=None, side=1):
    return (arm, "entry", start, start, side, start if received is None else received)


def exit_report(arm, start, end, received, side=1):
    return (arm, "exit", start, end, side, received)


class ReservationReferenceTests(unittest.TestCase):
    def test_wld_stays_reserved_through_reported_exit(self):
        reports = [
            entry("WLD", 0), exit_report("WLD", 0, 10, 13),
            entry("WLD", 10), entry("WLD", 12), entry("WLD", 13),
            entry("WLD", 14),
        ]
        history = reservations(reports)
        self.assertEqual([x["accepted"] for x in history],
                         [(("WLD", 0),), (), (), (), (("WLD", 14),)])
        self.assertEqual([x["active"] for x in history],
                         [(("WLD", 0),)] * 4 + [(("WLD", 14),)])
        self.assertEqual([x["blocked"] for x in history],
                         [(), (("WLD", 10),), (("WLD", 12),),
                          (("WLD", 13),), ()])

    def test_algo_batch_remains_locked_after_partial_release(self):
        reports = [
            entry("ALGO-120", 0), entry("ALGO-240", 0), entry("WLD", 0),
            exit_report("ALGO-120", 0, 10, 12),
            exit_report("ALGO-240", 0, 20, 23),
            entry("ALGO-120", 13), entry("ALGO-240", 13), entry("ALGO-240", 23),
            entry("ALGO-120", 24), entry("ALGO-240", 24),
        ]
        history = reservations(reports)
        self.assertEqual(history[0]["accepted"],
                         (("ALGO-120", 0), ("ALGO-240", 0), ("WLD", 0)))
        self.assertEqual(history[1]["active"], (("ALGO-240", 0), ("WLD", 0)))
        self.assertEqual(history[1]["blocked"], (("ALGO-120", 13), ("ALGO-240", 13)))
        self.assertEqual(history[2]["blocked"], (("ALGO-240", 23),))
        self.assertEqual(history[3]["accepted"], (("ALGO-120", 24), ("ALGO-240", 24)))
        self.assertEqual(history[3]["active"],
                         (("ALGO-120", 24), ("ALGO-240", 24), ("WLD", 0)))

    def test_repeated_reports_keep_first_receipt_and_do_not_double_count(self):
        reports = [
            entry("WLD", 0, 3), entry("WLD", 0, 1), entry("WLD", 0, 3),
            exit_report("WLD", 0, 10, 15), exit_report("WLD", 0, 10, 12),
            exit_report("WLD", 0, 10, 15), entry("WLD", 12), entry("WLD", 13),
        ]
        expected = reservations(reports)
        self.assertEqual(expected, reservations(list(reversed(reports))))
        self.assertEqual(expected[0]["active"], (("WLD", 0),))
        self.assertEqual(expected[1]["blocked"], (("WLD", 12),))
        self.assertEqual(expected[2]["accepted"], (("WLD", 13),))

    def test_gap_does_not_create_a_release_or_retry_blocked_entries(self):
        reports = [
            entry("ALGO-120", 0), entry("WLD", 1),
            entry("ALGO-240", 10), entry("WLD", 11),
            exit_report("WLD", 1, 12, 20), entry("WLD", 21),
            entry("ALGO-120", 100),
        ]
        history = reservations(reports)
        self.assertEqual(history[2]["blocked"], (("ALGO-240", 10),))
        self.assertEqual(history[3]["blocked"], (("WLD", 11),))
        self.assertEqual(history[4]["accepted"], (("WLD", 21),))
        self.assertEqual(history[4]["active"], (("ALGO-120", 0), ("WLD", 21)))
        self.assertEqual(history[5]["blocked"], (("ALGO-120", 100),))

    def test_missing_wld_exit_and_blocked_exit_cannot_release_old_position(self):
        reports = [
            entry("WLD", 0, received=5), entry("WLD", 1),
            exit_report("WLD", 1, 2, 3), entry("WLD", 4),
            entry("WLD", 100),
        ]
        history = reservations(reports)
        self.assertEqual(history[0]["accepted"], (("WLD", 0),))
        for row in history[1:]:
            self.assertEqual(row["active"], (("WLD", 0),))
            self.assertEqual(row["blocked"], (("WLD", row["time"]),))

    def test_conflicts_and_invalid_clocks_fail_closed(self):
        cases = [
            [entry("WLD", 0), entry("WLD", 0, side=-1)],
            [entry("WLD", 0), exit_report("WLD", 0, 10, 12),
             exit_report("WLD", 0, 11, 12)],
            [entry("WLD", 0), exit_report("WLD", 0, 10, 12, side=-1)],
            [exit_report("WLD", 0, 10, 12)],
            [entry("WLD", 0), exit_report("WLD", 0, 10, 9)],
        ]
        for reports in cases:
            with self.subTest(reports=reports), self.assertRaises(ValueError):
                reservations(reports)

    def test_same_model_bar_round_trip_is_not_an_instant_release(self):
        reports = [
            entry("WLD", 0), exit_report("WLD", 0, 30, 35),
            entry("WLD", 30, side=-1), entry("WLD", 35, side=-1),
            entry("WLD", 36, side=-1),
        ]
        history = reservations(reports)
        self.assertEqual(history[1]["blocked"], (("WLD", 30),))
        self.assertEqual(history[2]["blocked"], (("WLD", 35),))
        self.assertEqual(history[3]["accepted"], (("WLD", 36),))


if __name__ == "__main__":
    unittest.main()
