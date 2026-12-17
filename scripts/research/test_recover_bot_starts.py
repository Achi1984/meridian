import json
import os
import unittest
from unittest.mock import patch

import recover_bot_starts as recovery


class ShadowRecoveryTests(unittest.TestCase):
    def test_paper_shadow_start_recovery(self):
        for name in ("solana-insentos-shadow", "hyperliquid-mm-shadow"):
            with self.subTest(workflow=name):
                self.assertEqual(recovery.TARGETS[name], 20)
                path = f"repos/Achi1984/meridian/actions/workflows/{name}.yml"
                for status, age, expect_dispatch in [
                    ("completed", 23 * 60, False),
                    ("completed", 24 * 60, True),
                    ("in_progress", 60 * 60, False),
                    ("queued", 60 * 60, False),
                ]:
                    with self.subTest(status=status, age=age):
                        runs = [{"created_at": "1970-01-01T00:00:00Z", "status": status}]
                        with (
                            patch.dict(os.environ, GITHUB_REPOSITORY="Achi1984/meridian"),
                            patch.dict(recovery.TARGETS, {name: 20}, clear=True),
                            patch.object(recovery.time, "time", return_value=age),
                            patch.object(recovery.subprocess, "check_output",
                                         return_value=json.dumps({"state": "active", "workflow_runs": runs})) as read,
                            patch.object(recovery.subprocess, "run") as dispatch,
                        ):
                            recovery.main()
                        self.assertEqual(read.call_count, 2)  # workflow state, then its runs
                        read.assert_any_call(["gh", "api", path])
                        read.assert_called_with(["gh", "api", path + "/runs?branch=main&per_page=10"])
                        if expect_dispatch:
                            dispatch.assert_called_once_with(
                                ["gh", "api", "-X", "POST", path + "/dispatches", "-f", "ref=main"],
                                check=True)
                        else:
                            dispatch.assert_not_called()


    def test_disabled_workflow_is_skipped_not_failed(self):
        name = "solana-insentos-shadow"
        with (
            patch.dict(os.environ, GITHUB_REPOSITORY="Achi1984/meridian"),
            patch.dict(recovery.TARGETS, {name: 20}, clear=True),
            patch.object(recovery.subprocess, "check_output",
                         return_value=json.dumps({"state": "disabled_manually"})) as read,
            patch.object(recovery.subprocess, "run") as dispatch,
        ):
            recovery.main()  # no SystemExit
        read.assert_called_once_with(["gh", "api", f"repos/Achi1984/meridian/actions/workflows/{name}.yml"])
        dispatch.assert_not_called()

    def test_missing_state_counts_as_error(self):
        with (
            patch.dict(os.environ, GITHUB_REPOSITORY="Achi1984/meridian"),
            patch.dict(recovery.TARGETS, {"short-radar": 15}, clear=True),
            patch.object(recovery.subprocess, "check_output", return_value=json.dumps({"workflow_runs": []})),
            patch.object(recovery.subprocess, "run") as dispatch,
        ):
            with self.assertRaises(SystemExit):
                recovery.main()
        dispatch.assert_not_called()


class RangeTrapRecoveryTests(unittest.TestCase):
    @staticmethod
    def ts(when):
        return recovery.datetime.fromisoformat(when + '+00:00').timestamp()

    def test_calendar_boundaries(self):
        for day in ('2026-12-05T23:59', '2026-12-06T06:20', '2026-12-21T00:00', '2027-12-06T12:00'):
            self.assertIsNone(recovery.study_slot('btc-range-trap', self.ts(day)))
        for now, slot in [('2026-12-06T06:21', '2026-12-06T06:21'),
                          ('2026-12-07T04:00', '2026-12-06T18:21'),
                          ('2026-12-20T23:59', '2026-12-20T18:21')]:
            self.assertEqual(recovery.study_slot('btc-range-trap', self.ts(now)), self.ts(slot))

    def test_recovery_dispatches_only_in_the_study(self):
        name = "btc-range-trap"
        self.assertIn(name, recovery.TARGETS)
        for when, due in [('2026-12-06T09:00', True), ('2026-12-21T09:00', False)]:
            with (
                patch.dict(os.environ, GITHUB_REPOSITORY="Achi1984/meridian"),
                patch.dict(recovery.TARGETS, {name: 720}, clear=True),
                patch.object(recovery.time, "time", return_value=self.ts(when)),
                patch.object(recovery.subprocess, "check_output",
                             return_value=json.dumps({"state": "active", "workflow_runs": []})) as read,
                patch.object(recovery.subprocess, "run") as dispatch,
            ):
                recovery.main()
            self.assertEqual(read.called, due)
            self.assertEqual(dispatch.called, due)

    def test_hybrid_first_slot_and_finalization_window(self):
        name = "btc-regime-hybrid"
        self.assertIn(name, recovery.TARGETS)
        for when, expected in [
            ('2026-12-06T12:13', None),
            ('2026-12-06T13:06', '2026-12-06T12:14'),
            ('2026-12-07T06:13', '2026-12-07T00:14'),
            ('2027-01-03T17:59', '2027-01-03T12:14'),
            ('2027-01-03T18:14', None),
        ]:
            with self.subTest(when=when):
                self.assertEqual(recovery.study_slot(name, self.ts(when)),
                                 self.ts(expected) if expected else None)

    def test_due_slot_action_and_retry(self):
        slot = self.ts('2026-12-06T06:21')
        last = dict(created_at='2026-12-05T22:08:00Z', status='completed', conclusion='success')
        self.assertNotEqual(recovery.study_action([last], slot+60, slot), 'dispatch')
        self.assertEqual(recovery.study_action([last], slot+240, slot), 'dispatch')
        launched = dict(last, created_at='2026-12-06T06:25:00Z')
        self.assertEqual(recovery.study_action([launched], slot+3600, slot), 'slot observed')
        failed = dict(launched, conclusion='failure')
        self.assertNotEqual(recovery.study_action([failed], slot+900, slot), 'dispatch')
        self.assertEqual(recovery.study_action([failed], slot+1200, slot), 'dispatch')
        self.assertEqual(recovery.study_action([dict(launched, status='queued')], slot+3600, slot),
                         'already queued or running')


if __name__ == "__main__":
    unittest.main()
