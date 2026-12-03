import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_altcoin_sustained_momentum import make_publication, iso, module as scorer
import altcoin_sustained_momentum_summary as summary
import first_sample_acquire as acquire


def publications(count):
    result = []
    histories = None
    for index in range(count):
        commit, timestamp, report, state = make_publication(index)
        series = state["observations"]["series"]
        if histories is None:
            histories = {ident: list(item["bars"]) for ident, item in series.items()}
        else:
            for asset in report["assets"]:
                ident = asset["id"]
                previous = histories[ident][-1]
                row = [previous[0] + scorer.frozen.STEP, previous[2], previous[2], 10]
                histories[ident].append(row)
                series[ident]["bars"] = histories[ident][-13:]
                asset["intervals"]["fiveMinute"].update(
                    openQuote=row[1], closeQuote=row[2], volumeQuote=row[3])
        result.append((commit, timestamp, report, state))
    return result


def score(pubs, freeze):
    report = scorer.study(pubs, iso(freeze))
    return {**report, "archiveRevision": pubs[-1][0], "publicationLimit": 153}


class SummaryTest(unittest.TestCase):
    def test_mature_negative_controls_are_not_warning_false_alarms(self):
        pubs = publications(15)
        report = score(pubs, pubs[0][1])
        metrics = report["prospectiveValidation"]["arms"]["frozenBreakout"]
        self.assertGreater(metrics["negativeWindows"], 0)
        self.assertEqual(metrics["warnings"], 0)
        text = summary.render(report)
        self.assertIn("nicht definiert", text)
        self.assertIn("Kontrollen negativ", text)
        self.assertIn("ALGO", text)
        self.assertIn(summary.timestamp(pubs[1][1]), text)
        self.assertEqual(text.count("| nicht definiert |"), 2)
        self.assertIn("Anteil positiver reifer Fenster 0,00 %", text)
        self.assertEqual(summary.hit_rate(1, 1), "50,00 %")

    def test_mature_warning_and_immature_warning_are_distinguished(self):
        pubs = publications(15)
        mature = score(pubs, pubs[0][1] - 1)
        immature = score(pubs[:1], pubs[0][1] - 1)
        self.assertIn("| 0,00 % |", summary.render(mature))
        self.assertIn("nicht definiert", summary.render(immature))
        self.assertGreater(mature["prospectiveValidation"]["arms"]["frozenBreakout"]["warning_miss"], 0)

    def test_missing_btc_and_empty_post_freeze_window(self):
        pub = make_publication()
        pub[2]["assets"].pop()
        missing = summary.render(score([pub], pub[1] - 1))
        self.assertIn("BTC-Referenz in 0 von 1", missing)
        self.assertIn("nicht definiert", missing)
        self.assertIn("keine Publikationen nach Regelveröffentlichung",
                      summary.render(score([pub], pub[1])))

    def test_acquires_full_paired_archive_with_non_scanner_tip_then_scores(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def git(*args, env=None):
                return subprocess.check_output(["git", "-C", directory, *args], env=env).decode().strip()
            git("init", "--quiet")
            git("config", "user.name", "Scout")
            git("config", "user.email", "scout@example.invalid")
            def commit(label, stamp):
                git("add", ".")
                env = {**os.environ, "GIT_AUTHOR_DATE": iso(stamp), "GIT_COMMITTER_DATE": iso(stamp)}
                git("commit", "-qm", label, env=env)
                return git("rev-parse", "HEAD")

            pubs = publications(3)
            commits = []
            for index, (_, stamp, report, state) in enumerate(pubs):
                (root / acquire.REPORT).write_text(json.dumps(report))
                if index != 2:
                    (root / acquire.STATE).write_bytes(gzip.compress(
                        json.dumps({"format": 1, "state": state}).encode(), mtime=0))
                if index == 1:
                    (root / acquire.ARTIFACT).write_text("{}")
                commits.append(commit("publish", stamp))
            (root / "unrelated.txt").write_text("maintenance")
            pin = commit("unrelated", pubs[-1][1] + 1000)
            archive = acquire.Archive(root, None, "https://github.com")
            selected = git("log", "--first-parent", "--format=%H", pin, "--", acquire.REPORT).splitlines()
            self.assertEqual(selected, commits[::-1])
            required = archive.required_blobs(selected, paired_comparison=True)
            selected_paths = {path for paths in required.values() for path in paths}
            self.assertEqual(selected_paths, {f"{sha}:{acquire.REPORT}" for sha in commits}
                             | {f"{sha}:{acquire.STATE}" for sha in commits[:2]})
            self.assertNotIn(f"{commits[0]}:{acquire.REPORT}", {
                path for paths in archive.required_blobs(selected).values() for path in paths})
            archived = list(scorer.frozen.archive(directory, pin, 153))
            self.assertIsNone(archived[-1][3])
            # Use the same CLI as Actions and ensure the renderer preserves its bytes.
            scored = subprocess.check_output([sys.executable, scorer.__file__, "--repo", directory,
                                              "--revision", pin, "--limit", "153"])
            source = root / "scorer.json"
            target = root / "summary.md"
            source.write_bytes(scored)
            with patch.object(sys, "argv", ["summary", "--input", str(source), "--output", str(target)]):
                summary.main()
            self.assertEqual(source.read_bytes(), scored)
            self.assertIn(pin, target.read_text())
            self.assertEqual(json.loads(scored)["window"]["toCommit"], commits[-1])
