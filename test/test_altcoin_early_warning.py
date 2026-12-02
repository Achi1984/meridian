import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/research"))
import altcoin_early_warning as radar


def iso(t):
    return datetime.fromtimestamp(t / 1000, timezone.utc).isoformat()


def row(end, close=100, volume=10):
    market = dict(base="ETH", quote="USDT", exchange="okx", symbol="ETH-USDT",
                  identitySource="coingecko-okex-bulk", observedAt=iso(end))
    candle = dict(startAt=iso(end - radar.STEP), endAt=iso(end), openQuote=100,
                  closeQuote=close, volumeQuote=volume, exchange="okx", symbol="ETH-USDT",
                  quoteCurrency="USDT", source="okx-eea-history-candles")
    return dict(id="ethereum", symbol="eth", rank=2, intervals=dict(
        status="available", market=market, fiveMinute=candle, observedAt=iso(end)))


def pulse(i):
    return (102, 30) if i == 12 else (113, 30) if i >= 14 else (100, 10)


def replay(n, skip=(), duplicate=False):
    for i in range(n):
        end = (i + 1) * radar.STEP
        rows = [] if i in skip else [row(end, *pulse(i))]
        report = {"observedAt": iso(end + 1_000), "assets": rows}
        yield str(i), end + 60_000, report
        if duplicate:
            yield f"{i}b", end + 61_000, report


class RadarTest(unittest.TestCase):
    def test_prepump_publication_and_lead(self):
        result = radar.study(replay(28, duplicate=True))
        self.assertEqual(len(result["warnings"]), 1)
        warning = result["warnings"][0]
        self.assertEqual((warning["commit"], warning["status"], warning["leadMs"]),
                         ("12", "hit", 540_000))
        self.assertEqual(result["exclusions"]["duplicateBar"], 28)
        self.assertEqual(result["eligible"], 16)
        self.assertEqual(result["matureWindowCounts"]["truePositive"], 1)
        self.assertGreater(result["matureWindowCounts"]["falseNegative"], 0)

    def test_missing_and_immature_unscored(self):
        self.assertEqual(radar.study(replay(17))["warnings"][0]["status"], "immature")
        self.assertEqual(radar.study(replay(27, skip=(13,)))["warnings"][0]["status"], "gap")
        self.assertEqual(radar.study(replay(27, skip=(5,)))["warnings"], [])

    def test_late_move_wrong_market_and_zero_volume(self):
        end = 13 * radar.STEP
        bars = [radar.extract(row(i * radar.STEP), i * radar.STEP, i * radar.STEP, "ethereum")
                for i in range(1, 13)]
        for close, volume, expected in ((102, 20, True), (106, 20, False), (102, 19, False),
                                        (102, 0, None)):
            candidate = radar.extract(row(end, close, volume), end, end, "ethereum")
            self.assertIs(radar.classify(bars + [candidate]), expected)
        asset = row(end)
        asset["intervals"]["market"]["symbol"] = "ETH-USD"
        self.assertIsNone(radar.extract(asset, end, end, "ethereum"))
        self.assertIsNone(radar.extract(row(end), end - 1, end, "ethereum"))
        self.assertIsNone(radar.extract(row(end), end, end + 601_000, "ethereum"))

    def test_pinned_local_git_entry(self):
        with tempfile.TemporaryDirectory() as repo:
            def git(*args):
                return subprocess.check_output(["git", "-C", repo, *args], env=dict(
                    os.environ, GIT_AUTHOR_NAME="test", GIT_COMMITTER_NAME="test",
                    GIT_AUTHOR_EMAIL="test@example.com", GIT_COMMITTER_EMAIL="test@example.com"))
            git("init", "-q")
            path = Path(repo, "spot-discovery.json")
            path.write_text('{"observedAt":"2026-01-01T00:00:00Z","assets":[]}')
            git("add", path.name)
            git("commit", "-qm", "publish")
            sha = git("rev-parse", "HEAD").decode().strip()
            result = radar.study(radar.archive(repo, sha, 10))
            self.assertEqual((result["publications"], result["lastCommit"]), (1, sha))
            with self.assertRaises(ValueError):
                list(radar.archive(repo, "HEAD", 10))
