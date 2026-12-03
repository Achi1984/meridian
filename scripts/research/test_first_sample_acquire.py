"""Tests for bounded, path-filtered acquisition of first-sample history."""
import base64
import json
import unittest
from unittest.mock import Mock, patch

import first_sample_acquire as acquire


class AcquisitionTest(unittest.TestCase):
    def setUp(self):
        self.api = Mock()
        self.archive = acquire.Archive("archive", self.api, "https://github.com")
        self.archive.check_filter_capability = Mock()
        self.sha = "a" * 40
        self.report = "b" * 40
        self.sidecar = "c" * 40
        self.state = "d" * 40

    def test_revision_and_branch_tip_validation(self):
        with self.assertRaises(acquire.AcquisitionError):
            acquire.valid_sha("main")
        with self.assertRaises(acquire.AcquisitionError):
            acquire.valid_sha("A" * 40)
        client = acquire.GitHub("owner/repo", "token", "https://api.github.com")
        client.get = Mock(return_value={"object": {"type": "commit", "sha": self.sha}})
        self.assertEqual(client.tip(), self.sha)
        client.get.assert_called_once_with("git/ref/heads/paper-dashboard-data", 100_000)

    def test_depth_expands_until_publications_have_parent(self):
        with patch.object(acquire, "PUBLICATION_LIMIT", 2), patch.object(acquire, "DEPTHS", (3, 10)):
            self.archive.git = Mock(side_effect=[
                b"", (self.sha + "\n").encode(), b"true\n",
                b"", (self.sha + "\n" + self.report + "\n").encode(), b"true\n",
            ])
            self.archive.is_shallow_boundary = Mock(side_effect=[True, False])
            self.assertEqual(self.archive.history(self.sha), [self.sha, self.report])
            fetches = [call for call in self.archive.git.call_args_list if "fetch" in call.args]
            self.assertEqual(len(fetches), 2)
            self.assertIn("--depth=10", fetches[1].args)
            self.assertIn("--filter=blob:none", fetches[0].args)

    def test_filter_capability_is_required_before_fetch(self):
        self.archive.check_filter_capability.side_effect = acquire.AcquisitionError("no filter")
        self.archive.git = Mock()
        with self.assertRaisesRegex(acquire.AcquisitionError, "no filter"):
            self.archive.history(self.sha)
        self.archive.git.assert_not_called()

    def test_server_filter_advertisement(self):
        archive = acquire.Archive("archive", self.api, "https://github.com")
        self.api.token = "token"
        with patch("first_sample_acquire.subprocess.run") as run:
            run.return_value.stderr = b"packet: ls-remote< fetch=shallow wait-for-done filter\n"
            archive.check_filter_capability()
            run.return_value.stderr = b"packet: ls-remote< fetch=shallow wait-for-done\n"
            with self.assertRaisesRegex(acquire.AcquisitionError, "did not advertise"):
                archive.check_filter_capability()

    def test_boundary_and_insufficient_history_fail_at_limit(self):
        with patch.object(acquire, "PUBLICATION_LIMIT", 1), patch.object(acquire, "DEPTHS", (3,)):
            self.archive.git = Mock(side_effect=[b"", (self.sha + "\n").encode(), b"true\n"])
            self.archive.is_shallow_boundary = Mock(return_value=True)
            with self.assertRaisesRegex(acquire.AcquisitionError, "history limit"):
                self.archive.history(self.sha)

    def test_complete_short_history_is_allowed(self):
        with patch.object(acquire, "PUBLICATION_LIMIT", 153), patch.object(acquire, "DEPTHS", (3,)):
            self.archive.git = Mock(side_effect=[b"", (self.sha + "\n").encode(), b"false\n"])
            self.archive.is_shallow_boundary = Mock(return_value=False)
            self.assertEqual(self.archive.history(self.sha), [self.sha])

    def test_archive_byte_limit_is_checked_after_fetch(self):
        with patch.object(acquire, "DEPTHS", (3,)):
            self.archive.git = Mock(return_value=b"")
            self.archive.check_archive_size = Mock(side_effect=acquire.AcquisitionError("byte limit"))
            with self.assertRaisesRegex(acquire.AcquisitionError, "byte limit"):
                self.archive.history(self.sha)
            self.archive.git.assert_called_once()

    def test_archive_size_rejects_excess(self):
        with patch("first_sample_acquire.os.walk", return_value=[("archive/.git", [], ["pack"])]), \
             patch("first_sample_acquire.os.stat") as stat, \
             patch.object(acquire, "MAX_GIT_ARCHIVE_BYTES", 10):
            stat.return_value.st_size = 11
            with self.assertRaisesRegex(acquire.AcquisitionError, "archive exceeds byte limit"):
                self.archive.check_archive_size()

    def test_git_object_reads_cannot_use_network_as_fallback(self):
        self.api.token = "unused-fixture"
        self.assertEqual(self.archive.git_env()["GIT_ALLOW_PROTOCOL"], "")
        self.assertNotEqual(self.archive.git_env(authenticated=True).get("GIT_ALLOW_PROTOCOL"), "")

    def test_selects_only_paths_scorer_will_read(self):
        entries = (
            f"100644 blob {self.report}\t{acquire.REPORT}\0"
            f"100644 blob {self.sidecar}\t{acquire.ARTIFACT}\0"
            f"100644 blob {self.state}\t{acquire.STATE}\0"
        ).encode()
        self.archive.is_shallow_boundary = Mock(return_value=False)
        self.archive.git = Mock(side_effect=[entries, (acquire.STATE + "\nunrelated.json\n").encode()])
        blobs = self.archive.required_blobs([self.sha])
        self.assertEqual(set(blobs), {self.report, self.state})
        self.assertEqual(blobs[self.state], [f"{self.sha}:{acquire.STATE}"])

    def test_missing_required_report_or_changed_state_fails(self):
        self.archive.is_shallow_boundary = Mock(return_value=False)
        sidecar = f"100644 blob {self.sidecar}\t{acquire.ARTIFACT}\0".encode()
        self.archive.git = Mock(side_effect=[sidecar, b""])
        with self.assertRaisesRegex(acquire.AcquisitionError, "required spot-discovery.json missing"):
            self.archive.required_blobs([self.sha])
        report = f"100644 blob {self.report}\t{acquire.REPORT}\0".encode()
        self.archive.git = Mock(side_effect=[sidecar + report, acquire.STATE.encode()])
        with self.assertRaisesRegex(acquire.AcquisitionError, "required spot-discovery-state.json.gz missing"):
            self.archive.required_blobs([self.sha])

    def test_absent_optional_sidecar_and_shallow_boundary_are_skipped(self):
        self.archive.is_shallow_boundary = Mock(side_effect=[True, False])
        self.archive.git = Mock(return_value=b"")
        self.assertEqual(self.archive.required_blobs([self.sha, self.report]), {})
        self.archive.git.assert_called_once()

    def test_blob_validation_and_missing_blob_are_visible(self):
        client = acquire.GitHub("owner/repo", "token", "https://api.github.com")
        client.get = Mock(return_value={"sha": self.report, "encoding": "base64", "size": 3,
                                        "content": base64.b64encode(b"abc").decode()})
        self.assertEqual(client.blob(self.report), b"abc")
        client.get.return_value["size"] = 4
        with self.assertRaisesRegex(acquire.AcquisitionError, "size mismatch"):
            client.blob(self.report)
        self.api.blob.side_effect = acquire.AcquisitionError("HTTP 404")
        with self.assertRaisesRegex(acquire.AcquisitionError, "required blob.*spot-discovery.json.*404"):
            self.archive.materialize({self.report: [f"{self.sha}:{acquire.REPORT}"]})

    def test_blob_hash_and_total_size_checked(self):
        self.api.blob.return_value = b"abc"
        self.archive.git = Mock(return_value=(self.state + "\n").encode())
        with self.assertRaisesRegex(acquire.AcquisitionError, "hash mismatch"):
            self.archive.materialize({self.report: [f"{self.sha}:{acquire.REPORT}"]})
        with patch.object(acquire, "MAX_TOTAL_BYTES", 2):
            with self.assertRaisesRegex(acquire.AcquisitionError, "total byte limit"):
                self.archive.materialize({self.report: [f"{self.sha}:{acquire.REPORT}"]})

    def test_bounds_cover_actual_post_activation_reports_only(self):
        self.archive.git = Mock(side_effect=[b"100", b"210"])
        needed = {self.report: [f"{self.sha}:{acquire.REPORT}", f"{self.sidecar}:{acquire.REPORT}"]}
        bounds = self.archive.bounds([self.sidecar, self.sha, self.state], needed)
        self.assertEqual(bounds["firstPublicationCommit"], self.sha)
        self.assertEqual(bounds["firstPublicationMs"], 100000)
        self.assertEqual(bounds["lastPublicationMs"], 210000)
        with self.assertRaisesRegex(acquire.AcquisitionError, "no post-activation"):
            self.archive.bounds([self.sha], {})

    def test_limit_metadata_tracks_selected_commits_not_yielded(self):
        with patch.object(acquire, "PUBLICATION_LIMIT", 2):
            metadata = acquire.acquisition_metadata([self.sha, self.report])
        self.assertTrue(metadata["selectionLimitReached"])
        self.assertEqual(metadata["selectedReportCommits"], 2)
        report = {"protocol": "first-sample-outcomes-v1", "limitReached": False,
                  "publications": 1, "rankBands": {"x": {"controls": 1}}}
        with patch("pathlib.Path.read_text", side_effect=[json.dumps(report), json.dumps(metadata)]), \
             patch("pathlib.Path.write_text") as write:
            acquire.attach_metadata("report.json", "metadata.json")
        result = json.loads(write.call_args.args[0])
        self.assertFalse(result["limitReached"])
        self.assertTrue(result["acquisition"]["selectionLimitReached"])
        self.assertEqual(result["publications"], 1)
        self.assertEqual(result["rankBands"], report["rankBands"])


if __name__ == "__main__":
    unittest.main()
