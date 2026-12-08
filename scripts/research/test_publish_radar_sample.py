import json
import unittest
from subprocess import CompletedProcess
from unittest.mock import patch

from publish_radar_sample import publish


class RadarPublicationTests(unittest.TestCase):
    endpoint = "repos/example/radar/contents/short-radar.json"
    payload = '{"branch":"paper-dashboard-data","sha":"old","content":"sample"}'
    conflict = CompletedProcess([], 1, "", "gh: competing commit (HTTP 409)")
    success = CompletedProcess([], 0, '{"commit":{"sha":"ok"}}', "")

    def simulate(self, results, current):
        put = patch("publish_radar_sample.subprocess.run", side_effect=results)
        get = patch("publish_radar_sample.subprocess.check_output", return_value=json.dumps(
            [{"name": "short-radar.json", "sha": current}]))
        self.put = self.enterContext(put)
        self.get = self.enterContext(get)
        self.enterContext(patch("publish_radar_sample.time.sleep"))

    def test_unrelated_branch_change_retries_identical_request(self):
        self.simulate([self.conflict, self.success], "old")
        self.assertEqual(publish(self.endpoint, self.payload), self.success.stdout)
        self.assertEqual(self.put.call_count, 2)
        self.assertEqual(self.put.call_args_list[0], self.put.call_args_list[1])

    def test_changed_radar_aborts(self):
        self.simulate([self.conflict], "new")
        with self.assertRaisesRegex(RuntimeError, "refusing to overwrite"):
            publish(self.endpoint, self.payload)
        self.assertEqual(self.put.call_count, 1)

    def test_radar_changed_after_first_retry_aborts(self):
        self.simulate([self.conflict, self.conflict], "old")
        self.get.side_effect = [
            json.dumps([{"name": "short-radar.json", "sha": "old"}]),
            json.dumps([{"name": "short-radar.json", "sha": "new"}]),
        ]
        with self.assertRaisesRegex(RuntimeError, "refusing to overwrite"):
            publish(self.endpoint, self.payload)
        self.assertEqual(self.put.call_count, 2)
        self.assertEqual(self.put.call_args_list[0], self.put.call_args_list[1])
        self.assertEqual(self.get.call_count, 2)

    def test_repeated_conflicts_are_bounded(self):
        self.simulate([self.conflict] * 4, "old")
        with self.assertRaisesRegex(RuntimeError, "HTTP 409"):
            publish(self.endpoint, self.payload)
        self.assertEqual(self.put.call_count, 4)

    def test_other_errors_remain_visible(self):
        self.simulate([CompletedProcess([], 1, "", "HTTP 403")], "old")
        with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
            publish(self.endpoint, self.payload)
        self.get.assert_not_called()
