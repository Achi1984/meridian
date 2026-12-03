import hashlib
import json
import unittest

from read_short_radar_state import fetch


class RadarSnapshotTest(unittest.TestCase):
    def fixture(self, raw):
        sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        calls = []
        def run(args):
            calls.append(args)
            path = args[-1]
            if "/commits?" in path:
                return json.dumps([{"sha": "commit123", "commit": {
                    "committer": {"date": "2026-12-01T21:00:00Z"}}}]).encode()
            if "short-radar.json?" not in path:
                return b'[{"name":"short-radar.json"}]'
            self.assertTrue(path.endswith("ref=commit123"))
            if args[0] == "-H":
                return raw
            return json.dumps({"sha": sha, "encoding": "none", "content": ""}).encode()
        return run, calls

    def test_large_raw_snapshot_matches_pinned_git_blob(self):
        raw = json.dumps({"padding": "x"*1_100_000}).encode()
        run, calls = self.fixture(raw)
        result, sha, stamp, revision = fetch("owner/repo", run)
        self.assertEqual(result, raw)
        self.assertEqual(len(sha), 40)
        self.assertEqual(stamp, "1796158800000")
        self.assertEqual(revision, "commit123")
        self.assertTrue(all("ref=commit123" in c[-1] for c in calls[-2:]))

    def test_mismatched_raw_content_fails_closed(self):
        raw = b'{"value":1}'
        run, _ = self.fixture(raw)
        def changed(args):
            return b'{"value":2}' if args[0] == "-H" else run(args)
        with self.assertRaisesRegex(ValueError, "SHA"):
            fetch("owner/repo", changed)

    def test_missing_remote_and_invalid_json(self):
        self.assertEqual(fetch("owner/repo", lambda args: b"[]"), (None, "", "", ""))
        run, _ = self.fixture(b"not json")
        with self.assertRaises(ValueError):
            fetch("owner/repo", run)


if __name__ == "__main__":
    unittest.main()
