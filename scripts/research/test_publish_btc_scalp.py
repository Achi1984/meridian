import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import publish_btc_scalp as publisher


class ScalpPublicationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        for key in ("SOURCE", "PRIOR", "OUTPUT"):
            self.enterContext(patch.object(publisher, key, Path(directory.name) / key))
        self.old = b'{"start":10, "cursor":20}\n'
        self.new = b'{"start":10, "cursor":30}\n'
        self.source = {"blob": publisher.git_blob(self.old), "revision": "previous"}
        self.current = self.source.copy()
        self.head = "old-head"
        self.snap = self.enterContext(patch.object(publisher, "snapshot",
                                      side_effect=lambda repo: (self.head, self.current.copy())))
        self.blob = self.enterContext(patch.object(publisher, "blob", return_value=self.old))
        self.commit = self.enterContext(patch.object(publisher, "commit_files"))
        self.error = subprocess.CalledProcessError(1, ["gh", "api"])

    def restore(self):
        publisher.restore("o/r")
        publisher.OUTPUT.write_bytes(self.new)

    def test_restore_fetches_pinned_blob_and_preserves_exact_bytes(self):
        self.restore()
        self.blob.assert_called_once_with("o/r", self.source["blob"])
        self.assertEqual(publisher.PRIOR.read_bytes(), self.old)
        self.assertEqual(json.loads(publisher.SOURCE.read_bytes()), self.source)
        self.blob.return_value = b"bad"
        with self.assertRaisesRegex(ValueError, "pinned blob"):
            publisher.restore("o/r")

    def test_branch_race_reuses_original_bytes(self):
        self.restore()

        def race(repo, head, contents, headline):
            self.assertEqual(contents, {publisher.REPORT: self.new})
            if head == "old-head":
                self.head = "new-head"
                publisher.OUTPUT.write_bytes(b"modified after first attempt")
                raise self.error
            return "commit"

        self.commit.side_effect = race
        self.assertEqual(publisher.publish("o/r"), "commit")
        self.assertEqual([x.args[1] for x in self.commit.call_args_list], ["old-head", "new-head"])

    def test_concurrent_replacement_or_edit_then_revert_is_rejected(self):
        self.restore()
        for changed in ("different", self.source["blob"]):
            self.current = {"blob": changed, "revision": "intervening"}
            with self.assertRaisesRegex(ValueError, "changed during replay"):
                publisher.publish("o/r")
        self.commit.assert_not_called()

    def test_identical_after_lost_response_or_retry_is_success(self):
        self.restore()

        def uncertain(*args):
            self.current = {"blob": publisher.git_blob(self.new), "revision": "applied"}
            raise self.error

        self.commit.side_effect = uncertain
        self.assertEqual(publisher.publish("o/r"), "already published")
        self.assertEqual(publisher.publish("o/r"), "already published")
        self.commit.assert_called_once()

    def test_seed_only_without_prior_history_and_reject_lost_local_input(self):
        self.current = {"blob": None, "revision": None}
        self.restore()
        self.blob.assert_not_called()
        self.assertFalse(publisher.PRIOR.exists())
        publisher.publish("o/r")
        self.commit.assert_called_once()
        self.current = self.source.copy()
        self.restore()
        publisher.PRIOR.unlink()
        with self.assertRaisesRegex(ValueError, "local replay input differs"):
            publisher.publish("o/r")

    def test_reject_reset_or_cursor_regression(self):
        self.restore()
        for invalid in [b"{}", b'{"start":999,"cursor":30}', b'{"start":10,"cursor":19}']:
            publisher.OUTPUT.write_bytes(invalid)
            with self.assertRaises(ValueError):
                publisher.publish("o/r")
        self.commit.assert_not_called()


class PinnedTreeTest(unittest.TestCase):
    def test_missing_file_with_history_cannot_initialize_new_cohort(self):
        responses = [{"object": {"sha": "tip"}}, {"tree": {"sha": "tree"}},
                     {"truncated": False, "tree": []}, [{"sha": "deleted"}]]
        with patch.object(publisher, "api", side_effect=responses) as api:
            with self.assertRaisesRegex(ValueError, "lost its published journal"):
                publisher.snapshot("o/r")
            self.assertIn("sha=tip", api.call_args.args[0])
