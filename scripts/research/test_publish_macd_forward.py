import json
import subprocess
import unittest
from unittest.mock import patch

import publish_macd_forward as runner
import macd_cross_paper as engine


class PublicationTest(unittest.TestCase):
    def setUp(self):
        self.now = 1800000001.0
        self.end = int(self.now * 1000) // runner.BAR * runner.BAR
        self.files = {}
        self.head = "first"

    def snapshot(self, repo):
        return self.head, {k: k for k in self.files}

    def commit(self, repo, head, contents):
        self.assertEqual(self.head, head)
        self.files = contents.copy()
        self.head = "second"
        return self.head

    def history(self, coin, frame, start, stop):
        return {t: [t, 100, 100, 100, 100] for t in range(start, stop, runner.BAR)}

    def test_single_pair_retry_and_frozen_terminal(self):
        with patch.object(runner.time, "time", side_effect=lambda: self.now), \
                patch.object(runner, "snapshot", side_effect=self.snapshot), \
                patch.object(runner, "api", return_value=[]), \
                patch.object(runner, "blob", side_effect=lambda repo, key: self.files[key]), \
                patch.object(runner, "commit", side_effect=self.commit) as publish, \
                patch.object(engine, "history", side_effect=self.history) as history:
            runner.publish("example/repo")
            first = self.files.copy()
            self.assertEqual(set(first), set(runner.FILES))
            self.assertEqual(json.loads(first[runner.REPORT])["asOf"], int(self.now*1000))
            runner.publish("example/repo")
            self.assertEqual(self.files, first)
            self.now += 3 * runner.BAR / 1000
            runner.publish("example/repo")
            terminal = self.files.copy()
            self.assertEqual(json.loads(terminal[runner.REPORT])["status"], "missed_observation_window")
            self.now += 3 * runner.BAR / 1000
            runner.publish("example/repo")
            self.assertEqual(self.files, terminal)
            self.assertEqual(publish.call_count, 2)
            self.assertEqual(history.call_count, 1)

    def test_branch_race_retries_same_observation_only(self):
        error = subprocess.CalledProcessError(1, ["gh"])
        for latest, retry in [({}, True), ({runner.STATE:"another",runner.REPORT:"pair"}, False)]:
            with self.subTest(retry=retry), patch.object(runner.time, "time", return_value=self.now), \
                    patch.object(runner, "snapshot", side_effect=[("a", {}), ("b", latest)]), \
                    patch.object(runner, "api", return_value=[]), \
                    patch.object(runner, "commit", side_effect=[error, "ok"]) as write, \
                    patch.object(engine, "history", side_effect=self.history) as history:
                if retry:
                    self.assertEqual(runner.publish("example/repo"), "ok")
                    self.assertEqual(write.call_args_list[0].args[2], write.call_args_list[1].args[2])
                else:
                    with self.assertRaises(subprocess.CalledProcessError):
                        runner.publish("example/repo")
                    self.assertEqual(write.call_count, 1)
                self.assertEqual(history.call_count, 1)

    def test_lost_pair_cannot_reset_cohort(self):
        with patch.object(runner, "snapshot", return_value=("new",{})), \
                patch.object(runner, "api", return_value=[{"sha":"previous"}]), \
                patch.object(runner, "run") as evaluate:
            with self.assertRaisesRegex(ValueError, "lost its checkpoint"):
                runner.publish("example/repo")
            evaluate.assert_not_called()

    def test_incomplete_pair_is_rejected(self):
        responses = [{"object":{"sha":"a"}},{"tree":{"sha":"b"}},{"truncated":False,"tree":[
            {"path":runner.REPORT,"sha":"report","mode":"100644","type":"blob"}]}]
        with patch.object(runner, "api", side_effect=responses):
            with self.assertRaisesRegex(ValueError,"incomplete MACD"):
                runner.snapshot("example/repo")
