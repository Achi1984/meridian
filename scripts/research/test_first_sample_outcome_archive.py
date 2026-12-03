"""Offline publication provenance, budget-fallback and denominator coverage."""
import copy
import gzip
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import first_sample_outcomes as outcomes
from test_first_sample_outcomes import assessment, finalize, publication


class ArchiveCoverageTest(unittest.TestCase):
    def write(self, repo, name, value):
        raw = json.dumps(value).encode()
        (repo / name).write_bytes(gzip.compress(raw, mtime=0) if name.endswith(".gz") else raw)

    def test_only_freshly_introduced_bound_sidecars_start_or_finalize_decisions(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            def git(*args, env=None):
                return subprocess.check_output(["git", "-C", str(repo), *args], env=env).decode().strip()
            git("init", "-q")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.com")
            def publish(item, include_sidecar=True):
                _, published, side, report, state = item
                self.write(repo, outcomes.REPORT, report)
                if include_sidecar:
                    self.write(repo, outcomes.ARTIFACT, side)
                    oid = git("hash-object", outcomes.ARTIFACT)
                    state[outcomes.STATE_KEY] = {"artifactBlob": oid, "observedMs": outcomes.millis(side["observedAt"])}
                else:
                    state.pop(outcomes.STATE_KEY, None)
                self.write(repo, outcomes.STATE, {"format": 1, "state": state})
                git("add", ".")
                env = {**os.environ, "GIT_AUTHOR_DATE": f"@{published // 1000} +0000",
                       "GIT_COMMITTER_DATE": f"@{published // 1000} +0000"}
                git("commit", "-qm", "publish", env=env)
                return git("rev-parse", "HEAD")
            origin = publication(0)
            assessment(origin, False)
            head = publish(origin)
            origin = (head, *origin[1:])
            verified = finalize(origin, "no_match")
            publish(verified)
            latest = publish(publication(2), include_sidecar=False)
            result = outcomes.study(outcomes.archive(repo, latest, 8))
            self.assertEqual(result["coverage"]["pairedPostActivationPublications"], 2)
            self.assertEqual(result["coverage"]["withoutPairedArtifact"], 1)
            row, = result["assessments"]
            self.assertEqual(row["directCoverage"]["observedCloses"], 2)
            self.assertEqual(row["publicationCommit"], head)
            # Later state cannot repair a stale or wrongly paired originating sample.
            altered = copy.deepcopy(origin)
            altered[4]["observations"]["pilotAttemptId"] = "elsewhere"
            self.assertEqual(outcomes.study([altered, verified])["assessments"], [])

    def test_global_ambiguity_survives_asset_filtering(self):
        origin = publication(0)
        assessment(origin, False)
        for key in ("route", "rank"):
            r = copy.deepcopy(origin)
            if key == "route":
                other = copy.deepcopy(r[3]["assets"][0])
                other.update(id="other", rank=900)
                r[3]["assets"].append(other)
            else:
                r[3]["assets"].extend([{"id":"a","rank":80}, {"id":"b","rank":80}])
            report, state = outcomes._compact_input(r[2], r[3], r[4], set())
            self.assertIsNone(outcomes._origin_bar((*r[:3], report, state)), key)

    def test_cutoff_pending_and_non_evaluable_are_separate_from_controls(self):
        origin = publication(0)
        assessment(origin, False)
        missing = publication(1)
        missing[2]["assessment"] = {**origin[2]["assessment"], "status": "insufficient_evidence",
                                     "decision": {"rawMatch": None, "status": "insufficient_evidence"}}
        result = outcomes.study([origin, missing])
        band = result["rankBands"]["101-500"]
        self.assertEqual((band["screenedAssessments"],band["controls"],band["unscoredScreenings"]), (2,0,2))
        self.assertIsNone(band["hitRate"])
        self.assertEqual({r["reason"] for r in result["unscoredScreenings"]},
                         {"awaiting_receipt","insufficient_evidence"})

if __name__ == "__main__":
    unittest.main()
