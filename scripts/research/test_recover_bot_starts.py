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


if __name__ == "__main__":
    unittest.main()
