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
                                         return_value=json.dumps({"workflow_runs": runs})) as read,
                            patch.object(recovery.subprocess, "run") as dispatch,
                        ):
                            recovery.main()
                        read.assert_called_once_with(["gh", "api", path + "/runs?branch=main&per_page=10"])
                        if expect_dispatch:
                            dispatch.assert_called_once_with(
                                ["gh", "api", "-X", "POST", path + "/dispatches", "-f", "ref=main"],
                                check=True)
                        else:
                            dispatch.assert_not_called()



class RangeTrapRecoveryTests(unittest.TestCase):
    @staticmethod
    def ts(when):
        return recovery.datetime.fromisoformat(when + '+00:00').timestamp()

    def test_calendar_boundaries(self):
        for day in ('2026-12-05T23:59', '2026-12-06T06:20', '2026-12-21T00:00', '2027-12-06T12:00'):
            self.assertIsNone(recovery.range_slot(self.ts(day)))
        for now, slot in [('2026-12-06T06:21', '2026-12-06T06:21'),
                          ('2026-12-07T04:00', '2026-12-06T18:21'),
                          ('2026-12-20T23:59', '2026-12-20T18:21')]:
            self.assertEqual(recovery.range_slot(self.ts(now)), self.ts(slot))

    def test_recovery_dispatches_only_in_the_study(self):
        name = "btc-range-trap"
        self.assertIn(name, recovery.TARGETS)
        for when, due in [('2026-12-06T09:00', True), ('2026-12-21T09:00', False)]:
            with (
                patch.dict(os.environ, GITHUB_REPOSITORY="Achi1984/meridian"),
                patch.dict(recovery.TARGETS, {name: 720}, clear=True),
                patch.object(recovery.time, "time", return_value=self.ts(when)),
                patch.object(recovery.subprocess, "check_output",
                             return_value=json.dumps({"workflow_runs": []})) as read,
                patch.object(recovery.subprocess, "run") as dispatch,
            ):
                recovery.main()
            self.assertEqual(read.called, due)
            self.assertEqual(dispatch.called, due)

    def test_due_slot_action_and_retry(self):
        slot = self.ts('2026-12-06T06:21')
        last = dict(created_at='2026-12-05T22:08:00Z', status='completed', conclusion='success')
        self.assertNotEqual(recovery.range_action([last], slot+60, slot), 'dispatch')
        self.assertEqual(recovery.range_action([last], slot+240, slot), 'dispatch')
        launched = dict(last, created_at='2026-12-06T06:25:00Z')
        self.assertEqual(recovery.range_action([launched], slot+3600, slot), 'slot observed')
        failed = dict(launched, conclusion='failure')
        self.assertNotEqual(recovery.range_action([failed], slot+900, slot), 'dispatch')
        self.assertEqual(recovery.range_action([failed], slot+1200, slot), 'dispatch')
        self.assertEqual(recovery.range_action([dict(launched, status='queued')], slot+3600, slot),
                         'already queued or running')


if __name__ == "__main__":
    unittest.main()
