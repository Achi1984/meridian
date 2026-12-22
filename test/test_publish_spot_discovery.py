import copy
import gzip
import hashlib
import json
import subprocess
import sys
from types import SimpleNamespace
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_spot_discovery as pub
import spot_observations
from spot_discovery import BINANCE, CG, build, collect, iso
from spot_observations import OKX, STEP
from test_spot_discovery import Pages, pages


class Git:
    def __init__(self, files):
        self.blobs = {}
        self.trees = {}
        self.commits = []
        self.head = self.save(files)
        self.conflict = None
        self.sampled_receipt = None
        self.report_receipt = None
        self.warning_receipt = None

    def save(self, files):
        tree = {}
        for path, data in files.items():
            sha = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            self.blobs[sha] = data
            tree[path] = sha
        head = str(len(self.trees) + 1)
        self.trees[head] = tree
        return head

    def api(self, path, payload=None):
        if path == "graphql":
            assert payload["variables"]["warningPath"] == pub.WARNING
            assert payload["variables"]["sampledPath"] == pub.SAMPLED_ASSESSMENT
            return {"data": {"repository": {"ref": {"target": {
                "oid": self.head, "tree": {"oid": self.head},
                "warningHistory": {"nodes": ([{"oid": self.warning_receipt[0],
                                               "committedDate": self.warning_receipt[1]}]
                                             if self.warning_receipt else [])},
                "reportHistory": {"nodes": ([{"oid": self.report_receipt[0],
                                              "committedDate": self.report_receipt[1]}]
                                            if self.report_receipt else [])},
                "sampledHistory": {"nodes": ([{"oid": self.sampled_receipt[0],
                                                "committedDate": self.sampled_receipt[1]}]
                                              if self.sampled_receipt else [])}}}}}}

        if "/git/ref/" in path:
            return {"object": {"sha": self.head}}
        if "/git/commits/" in path:
            return {"tree": {"sha": path.rsplit("/", 1)[1]}}
        if "/git/trees/" in path:
            tree = self.trees[path.rsplit("/", 1)[1]]
            return {"truncated": False, "tree": [
                {"path": name, "sha": sha, "type": "blob", "mode": "100644"}
                for name, sha in tree.items()]}
        if "/commits?" in path:
            return []
        raise AssertionError(path)

    def blob(self, repo, sha):
        return self.blobs[sha]

    def commit(self, repo, head, contents, headline, deletions=()):
        if self.conflict:
            action, self.conflict = self.conflict, None
            action(self)
            raise subprocess.CalledProcessError(1, "gh")
        if head != self.head:
            raise subprocess.CalledProcessError(1, "gh")
        files = {path: self.blobs[sha] for path, sha in self.trees[head].items()}
        files.update(contents)
        for path in deletions:
            del files[path]
        self.head = self.save(files)
        self.commits.append((headline, copy.copy(contents), deletions))
        return self.head

    def modify(self, changes):
        files = {path: self.blobs[sha] for path, sha in self.trees[self.head].items()}
        for path, value in changes.items():
            if value is None:
                files.pop(path, None)
            else:
                files[path] = value
        self.head = self.save(files)


def fixture(now, events_per_day=288):
    state = None
    for day in range(30):
        at = now - timedelta(days=30 - day)
        data = pages(at)
        for page in data:
            for item in page:
                rank = item["market_cap_rank"]
                item["current_price"] = round(0.13 + rank * 0.073 + day * 0.019, 6)
                item["total_volume"] = 100_000 + rank * 173 + day * 391
        rows, cov = collect(Pages(data), at)
        _, state = build(rows, cov, {}, state, at)
    state["updatedAt"] = iso(now - timedelta(minutes=5))
    start = now - timedelta(days=90)
    state["signals"] = []
    for i in range(90 * events_per_day):
        at = iso(start + timedelta(minutes=i * 1440 // events_per_day))
        ident = "dropped-asset" if i == 0 else f"coin-{i % 1000 + 1}"
        state["signals"].append({
            "version": 1, "eventId": hashlib.sha256(f"event-{i}".encode()).hexdigest(),
            "id": ident, "type": "reentry", "rank": i % 1000 + 1, "band": "top_1000",
            "detectedAt": at, "firstObservedAt": at, "assetFirstObservedAt": at,
            "rankObservedAt": at, "reason": "Re-entered the ranked universe",
            "detectionCriteria": {"entry": "reentry"}, "market": None,
            "marketStatus": "unknown", "marketReason": "no_verified_market",
            "quote": None, "quoteAt": None, "quoteStatus": "unknown",
            "quoteReason": "no_closed_candle",
            "assetIdentity": {"provider": "coingecko", "id": ident}})
    end = int(now.timestamp() * 1000) // 300000 * 300000
    series, markets = {}, {}
    for i in range(1, 201):
        ident = f"coin-{i}"
        symbol = f"S{i}USDT"
        bars = [[end - (288 - n) * 300000, round(0.27 + i * .12 + n * .00123, 6),
                 round(0.271 + i * .12 + n * .00127, 6), round(1500 + n * 2.71 + i * 7.13, 3)]
                for n in range(288)]
        series[ident] = {"symbol": symbol, "bars": bars, "watermark": end,
                         "windowStart": end - 86400000, "windowEnd": end,
                         "windowMissing": [], "agedOutMissing": [], "lastTopAt": iso(now)}
        markets[ident] = {"market": {"exchange": "binance", "symbol": symbol, "base": f"S{i}",
                                      "quote": "USDT", "identitySource": "coingecko-binance-ticker",
                                      "observedAt": iso(now)}, "checkedAt": iso(now)}
    state["observations"] = {"series": series, "markets": markets, "barHistory": {}}
    return state


class PublisherTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc).replace(microsecond=0)

    def test_native_fallback_and_retries_share_a_publication_slot(self):
        created = "2026-12-02T08:05:48Z"
        slot = pub.publication_slot(created)
        self.assertEqual(pub.publication_slot(created, str(slot)), slot)
        self.assertEqual(pub.publication_slot("2026-12-02T08:10:01Z", str(slot)), slot)
        for invalid in ("oops", str(slot+1), str(slot+300000), str(slot-600000)):
            with self.assertRaises(ValueError):
                pub.publication_slot(created, invalid)
        with patch.object(pub, "snapshot", return_value=("receipt", None, {"publicationSlotMs":slot})), \
                patch.object(pub, "collect") as collect:
            self.assertEqual(pub.run("owner/repo", slot), "receipt")
            self.assertEqual(pub.run("owner/repo", slot - 300000), "receipt")
            collect.assert_not_called()

    def test_summary_distinguishes_eligibility_mapping_and_intervals(self):
        rows = [{"id": "a", "market_cap_rank": 1}, {"id": "b", "market_cap_rank": 100},
                {"id": "c", "market_cap_rank": 101}]
        observations = {"a": {"market": {"exchange": "okx", "observedAt": iso(self.now)}, "fiveMinute": {}, "fifteenMinute": None},
                        "b": {"market": {"exchange": "binance", "observedAt": iso(self.now)}, "fiveMinute": {"endAt": iso(self.now), "bars": [1]},
                              "fifteenMinute": {"bars": [1, 2, 3]}},
                        "c": {"market": {"exchange": "okx"}}}
        by_band = {"top500": {"ranked": 1, "mapped": 1, "eligible": 1, "attempted": 1,
                              "observed": 1, "empty": False, "reasons": {"observed": 1}},
                   "top1000": {"ranked": 0, "mapped": 0, "eligible": 0, "attempted": 0,
                               "observed": 0, "empty": True, "reasons": {}}}
        state = {"observations": {"diagnostics": {
            "okx": {"http403": 1}, "pilot101To1000": {"byBand": by_band}}}}
        summary = pub.observation_summary(rows, observations, state, self.now)
        self.assertEqual(summary["top100"], {"eligible": 2, "mapped": 2, "attempted": 0, "observed": 0,
                                              "fiveMinute": 1, "fifteenMinute": 1})
        self.assertEqual(summary["diagnostics"], {
            "okx": {"http403": 1}, "pilot101To1000": {"byBand": by_band}})
        self.assertEqual(summary["rank101To1000"]["byBand"], by_band)

    def test_diagnostic_is_read_only_and_handles_no_ranked_data(self):
        coverage = {"status": "unavailable", "uniqueAssets": 0, "staleAssets": [], "pages": []}
        with patch.object(pub.Client, "get", side_effect=TimeoutError), patch.object(pub, "collect", return_value=([], coverage)), \
                patch.object(pub, "intervals") as intervals, patch.object(pub, "snapshot") as snapshot:
            result = pub.diagnose()
        intervals.assert_not_called()
        snapshot.assert_not_called()
        self.assertEqual(result["observationCollection"]["top100"]["eligible"], 0)
        self.assertEqual(result["examples"], [])

    def test_diagnostic_examples_are_bounded(self):
        rows = [{"id": f"coin-{i}", "market_cap_rank": i} for i in range(1, 6)]
        coverage = {"status": "partial", "uniqueAssets": 5, "staleAssets": [], "pages": []}
        observations = {row["id"]: {"market": {}, "fiveMinute": {"bars": [1]},
                                     "fifteenMinute": {"bars": [1, 2, 3]}} for row in rows}
        with patch.object(pub.Client, "get", side_effect=TimeoutError), patch.object(pub, "collect", return_value=(rows, coverage)), \
                patch.object(pub, "intervals", return_value=observations):
            result = pub.diagnose()
        self.assertEqual([example["rank"] for example in result["examples"]], [1, 2, 3])

    def patches(self, git):
        return patch.multiple(pub, api=git.api, blob=git.blob, commit_files=git.commit)

    def test_publisher_recovers_bitcoin_from_legacy_quote_side_collision(self):
        now = self.now.replace(second=0)
        now -= timedelta(minutes=now.minute % 5)

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls.current

        Clock.current = now

        class Provider:
            def __init__(self):
                self.calls = []

            def get(self, root, path, params=None):
                self.calls.append((root, path, params))
                if root == BINANCE:
                    raise OSError("unavailable")
                if root == CG and path.endswith("/tickers"):
                    ticker = {"coin_id": "bitcoin", "base": "BTC", "target": "USDT",
                              "target_coin_id": "tether", "market": {"identifier": "okex"},
                              "is_stale": False, "is_anomaly": False, "last_fetch_at": iso(Clock.current)}
                    reverse = {**ticker, "coin_id": "tether", "base": "USDT",
                               "target": "BTC", "target_coin_id": "bitcoin"}
                    return {"tickers": [ticker, reverse]}
                if root == OKX and path == "/public/instruments":
                    return {"code": "0", "data": [
                        {"instType": "SPOT", "state": "live", "instId": f"{base}-USDT",
                         "baseCcy": base, "quoteCcy": "USDT"} for base in ("BTC", "S101", "S501")]}
                if root == OKX and path == "/market/tickers":
                    return {"code": "0", "data": [
                        {"instId": f"{base}-USDT", "last": "11", "ts": str(int(Clock.current.timestamp() * 1000))}
                        for base in ("BTC", "S101", "S501")]}
                if root == OKX and path == "/market/history-candles":
                    end = int(Clock.current.timestamp() * 1000)
                    return {"code": "0", "data": [
                        [str(end - i * STEP), "10", "12", "9", "11", "2", "3", "50", "1"]
                        for i in (1, 2, 3) if end - i * STEP < int(params["after"])]}
                raise AssertionError((root, path))

        old = {"exchange": "okx", "symbol": "BTC-USDT", "base": "BTC", "quote": "USDT",
               "identitySource": "coingecko-okex-ticker", "observedAt": iso(now)}
        cache = {ident: {"checkedAt": iso(now), "market": dict(old), "candidates": [dict(old)],
                         "venues": ["okx"], "mappingVersion": 2} for ident in ("bitcoin", "tether")}
        for rank in (101, 501):
            ident, base = f"coin-{rank}", f"S{rank}"
            market = {**old, "symbol": f"{base}-USDT", "base": base, "baseCoinId": ident}
            cache[ident] = {"checkedAt": iso(now), "market": market, "candidates": [market],
                            "venues": ["okx"], "mappingVersion": 2}
        state = {"schemaVersion": 1, "baselineAt": None, "assets": {}, "signals": [],
                 "updatedAt": iso(now - timedelta(minutes=5)), "observations": {
                     "markets": cache, "okxBulkPage": {"checkedAt": iso(now), "observedAt": iso(now),
                                                       "pairs": [["bitcoin", "BTC"], ["tether", "BTC"]]}}}
        data = pages(now)
        data[0][0].update(id="bitcoin", symbol="btc")
        data[0][2].update(id="tether", symbol="usdt")
        rows, coverage = collect(Pages(data), now)
        rows = [r for r in rows if r["market_cap_rank"] in (1, 3, 101, 501)]
        git = Git({pub.STATE: pub.encoded(state), pub.REPORT: b"{}"})
        provider = Provider()
        with self.patches(git), patch.object(pub, "Client", return_value=provider), \
                patch.object(pub, "collect", side_effect=lambda client: (rows, copy.deepcopy(coverage))), \
                patch.object(pub, "datetime", Clock), patch.object(spot_observations, "datetime", Clock), \
                patch.object(pub, "okx_page_experiment_enabled", return_value=False):
            for rank in (101, 501):
                provider.calls.clear()
                pub.run("owner/repo")
                report = json.loads(git.blobs[git.trees[git.head][pub.REPORT]])
                by_id = {asset["id"]: asset for asset in report["assets"]}
                btc = by_id["bitcoin"]["intervals"]
                self.assertEqual((btc["status"], btc["market"]["exchange"], btc["market"]["symbol"]),
                                 ("available", "okx", "BTC-USDT"))
                self.assertIsNotNone(btc["fiveMinute"])
                self.assertIsNone(by_id["tether"]["intervals"]["market"])
                self.assertFalse(any(path == "/coins/tether/tickers" for _, path, _ in provider.calls))
                saved = json.loads(gzip.decompress(git.blobs[git.trees[git.head][pub.STATE_GZ]]))
                self.assertNotIn("tether", saved["state"]["observations"]["markets"])
                pilot = report["coverage"]["observationCollection"]["rank101To1000"]
                self.assertEqual((pilot["attempted"], pilot["observed"]), (1, 1))
                self.assertEqual(by_id[f"coin-{rank}"]["intervals"]["status"], "available")
                self.assertLessEqual(sum(root == CG for root, _, _ in provider.calls), 4)
                self.assertLessEqual(sum(path == "/market/history-candles" and
                                         params["instId"] != "BTC-USDT"
                                         for _, path, params in provider.calls), 3)
                Clock.current += timedelta(minutes=5)

    def test_90_day_legacy_migration_publication_and_dropout_enrichment(self):
        state = fixture(self.now)
        original = copy.deepcopy(state["signals"])
        self.assertGreater(pub.payload_size({pub.STATE: pub.encoded(state)}), 8_000_000)
        git = Git({pub.STATE: pub.encoded(state), pub.REPORT: b"{}"})
        rows, cov = collect(Pages(pages(self.now)), self.now)
        market = {"exchange": "binance", "symbol": "DROPUSDT", "base": "DROP",
                  "quote": "USDT", "identitySource": "coingecko-binance-ticker",
                  "observedAt": iso(self.now)}
        obs = {"dropped-asset": {"market": market, "quote": {
            "price": 13.7821, "currency": "USDT", "source": "binance_ticker",
            "observedAt": iso(self.now)}}}
        with self.patches(git), patch.object(pub, "collect", return_value=(rows, cov)), \
                patch.object(pub, "intervals", return_value=obs):
            pub.run("owner/repo")
            _, _, restored = pub.snapshot("owner/repo")
        self.assertEqual(len(restored["signals"]), 90 * 288)
        self.assertEqual(restored["signals"][1:], original[1:])
        self.assertEqual(restored["signals"][0]["quote"]["price"], 13.7821)
        self.assertEqual(restored["signals"][0]["market"]["symbol"], "DROPUSDT")
        self.assertEqual(restored["observations"], state["observations"])
        self.assertGreaterEqual(len(restored["assets"]["coin-1"]["history"]), 30)
        self.assertNotIn(pub.STATE, git.trees[git.head])
        self.assertIn(pub.STATE, git.commits[-1][2])
        self.assertTrue(any("Stage" in c[0] for c in git.commits))
        self.assertTrue(all(pub.payload_size(c[1]) <= pub.MAX_COMMIT_INPUT_BYTES for c in git.commits))
        report = json.loads(git.blobs[git.trees[git.head][pub.REPORT]])
        self.assertEqual(report["signalCount"], 90 * 288)
        self.assertEqual(len(report["signals"]), 50)

    def test_31_daily_publications_retain_90_day_history_and_observations(self):
        start = self.now - timedelta(days=31)
        state = fixture(start, events_per_day=180)
        initial_events = copy.deepcopy(state["signals"])
        envelope, archives = pub.prepare_state(state)
        git = Git({pub.STATE_GZ: envelope, pub.REPORT: b"{}", **archives})
        day = start

        def fake_intervals(client, rows, current, **kwargs):
            end = int(day.timestamp() * 1000) // 300000 * 300000
            series, markets, observations = {}, {}, {}
            for item in rows[:100]:
                ident, rank = item["id"], item["market_cap_rank"]
                symbol = f"S{rank}USDT"
                market = {"exchange": "binance", "symbol": symbol, "base": f"S{rank}",
                          "quote": "USDT", "identitySource": "coingecko-binance-ticker",
                          "observedAt": iso(day)}
                bars = [[end - (288 - n) * 300000, round(item["current_price"] * (1 + n / 15000), 6),
                         round(item["current_price"] * (1 + (n + 1) / 15000), 6),
                         round(1000 + rank * 10 + n * 1.37, 3)] for n in range(288)]
                series[ident] = {"symbol": symbol, "bars": bars, "watermark": end,
                                 "windowStart": end - 86400000, "windowEnd": end,
                                 "windowMissing": [], "agedOutMissing": [], "lastTopAt": iso(day)}
                markets[ident] = {"market": market, "checkedAt": iso(day)}
                observations[ident] = {
                    "market": market, "fiveMinute": None, "fifteenMinute": None,
                    "observedAt": iso(day), "status": "available",
                    "barCoverage": {"windowStartAt": iso(day - timedelta(days=1)),
                                    "windowEndAt": iso(day), "contiguousThrough": iso(day),
                                    "missing": [], "agedOutMissing": [], "storedBars": 288,
                                    "agedOutMissingTruncated": False, "historyTruncated": None}}
            if (day - start).days == 5:
                market = {"exchange": "binance", "symbol": "DROPUSDT", "base": "DROP", "quote": "USDT",
                          "identitySource": "coingecko-binance-ticker", "observedAt": iso(day)}
                observations["dropped-asset"] = {"market": market, "quote": {
                    "price": 7.6842, "currency": "USDT", "source": "binance_ticker", "observedAt": iso(day)}}
            current["observations"] = {"series": series, "markets": markets, "barHistory": {}}
            return observations

        with self.patches(git), patch.object(pub, "intervals", side_effect=fake_intervals), \
                patch.object(pub, "datetime") as clock:
            for index in range(1, 32):
                day = start + timedelta(days=index)
                clock.now.return_value = day
                data = pages(day)
                for page in data:
                    for item in page:
                        rank = item["market_cap_rank"]
                        item["current_price"] = round(0.17 + rank * .079 + index * .0137, 6)
                        item["total_volume"] = 2_000_000 + rank * 271 + index * 801
                        item["market_cap"] = 100_000_000 + rank * 10031
                data[0][0]["id"] = f"new-asset-{index}"
                rows, coverage = collect(Pages(data), day)
                with patch.object(pub, "collect", return_value=(rows, coverage)):
                    pub.run("owner/repo")
                _, _, restored = pub.snapshot("owner/repo")
                self.assertEqual(len(restored["signals"]), len(initial_events) + index)
                self.assertEqual(restored["signals"][0]["eventId"], initial_events[0]["eventId"])
                self.assertEqual(len(restored["observations"]["series"]), 100)
                self.assertEqual(len(restored["observations"]["series"]["coin-2"]["bars"]), 288)
                if index >= 5:
                    self.assertEqual(restored["signals"][0]["quote"]["price"], 7.6842)
                if index == 30:
                    legacy_payload = {pub.STATE: pub.encoded(restored),
                                      pub.REPORT: git.blobs[git.trees[git.head][pub.REPORT]],
                                      pub.BARS: git.blobs[git.trees[git.head][pub.BARS]]}
                    self.assertGreater(pub.payload_size(legacy_payload), pub.MAX_COMMIT_INPUT_BYTES)
        self.assertEqual(len(restored["assets"]["coin-2"]["history"]), 31)
        self.assertEqual(restored["signals"][-1]["id"], "new-asset-31")
        self.assertTrue(all(pub.payload_size(contents) + len(pub.encoded(
            [{"path": p} for p in deletions])) <= pub.MAX_COMMIT_INPUT_BYTES
                            for _, contents, deletions in git.commits))
        self.assertLess(len(git.blobs[git.trees[git.head][pub.REPORT]]), pub.MAX_REPORT_BYTES)
        self.assertLess(len(git.blobs[git.trees[git.head][pub.BARS]]), pub.MAX_REPORT_BYTES)

    def test_missing_corrupt_archive_and_gzip_bomb_fail_closed(self):
        state = {"schemaVersion": 1, "baselineAt": None, "assets": {}, "updatedAt": iso(self.now),
                 "signals": [{"id": "a"}]}
        envelope, archives = pub.prepare_state(state)
        name, content = next(iter(archives.items()))
        for files in ({pub.STATE_GZ: envelope, pub.REPORT: b"{}"},
                      {pub.STATE_GZ: envelope, pub.REPORT: b"{}", name: content + b"x"}):
            git = Git(files)
            with self.patches(git), self.assertRaises((ValueError, OSError)):
                pub.snapshot("owner/repo")
            self.assertEqual(git.commits, [])
        git = Git({pub.STATE_GZ: gzip.compress(b"x" * 1000), pub.REPORT: b"{}"})
        with self.patches(git), patch.object(pub, "MAX_STATE_BYTES", 100), \
                self.assertRaisesRegex(ValueError, "gzip exceeds"):
            pub.snapshot("owner/repo")

    def test_retry_rejects_state_conflict_and_retries_unrelated_change(self):
        state = {"schemaVersion": 1, "baselineAt": None, "assets": {}, "updatedAt": iso(self.now),
                 "signals": []}
        files = {pub.STATE: pub.encoded(state), pub.REPORT: b"{}"}
        for conflicting in (False, True):
            git = Git(files)
            with self.patches(git):
                head, source, _ = pub.snapshot("owner/repo")
                git.conflict = lambda g: g.modify({pub.REPORT if conflicting else "unrelated": b"changed"})
                if conflicting:
                    with self.assertRaisesRegex(ValueError, "changed"):
                        pub.publish_with_retry("owner/repo", head, source, {"out": b"x"}, "test")
                    self.assertEqual(git.commits, [])
                else:
                    pub.publish_with_retry("owner/repo", head, source, {"out": b"x"}, "test")
                    self.assertEqual(len(git.commits), 1)

    def test_sampled_assessment_receipt_and_snapshot_publish_are_atomic(self):
        observed = self.now - timedelta(minutes=5)
        stamp = iso(observed)
        sampled = {"protocol": "sampled-first-sample-v1", "observedMs": int(observed.timestamp() * 1000),
                   "seen": [], "cooldowns": {}, "pending": None}
        state = {"schemaVersion": 1, "baselineAt": None, "assets": {}, "signals": [],
                 "updatedAt": stamp, pub.SAMPLED_ASSESSMENT_STATE: sampled}
        artifact = {"protocol": "sampled-first-sample-v1", "mode": "observe_only",
                    "observedAt": stamp, "assessment": {"status": "no_sample"}}
        sampled["artifactBlob"] = pub.blob_sha(pub.encoded(artifact))
        envelope, _ = pub.prepare_state(state)
        git = Git({pub.STATE_GZ: envelope, pub.REPORT: b"{}",
                   pub.SAMPLED_ASSESSMENT: pub.encoded(artifact)})
        git.sampled_receipt = git.report_receipt = ("a" * 40, stamp)
        with self.patches(git):
            receipt = []
            head, source, loaded = pub.snapshot("owner/repo", [], receipt)
            self.assertEqual(receipt, [("a" * 40, int(observed.timestamp() * 1000))])
            self.assertEqual(loaded[pub.SAMPLED_ASSESSMENT_STATE], sampled)
            self.assertEqual(source[-1], hashlib.sha1(
                b"blob " + str(len(pub.encoded(artifact))).encode() + b"\0"
                + pub.encoded(artifact)).hexdigest())

            next_state = dict(state, updatedAt=iso(self.now))
            next_artifact = dict(artifact, observedAt=iso(self.now))
            next_state[pub.SAMPLED_ASSESSMENT_STATE] = dict(
                sampled, observedMs=int(self.now.timestamp() * 1000))
            next_envelope, _ = pub.prepare_state(next_state)
            contents = {pub.REPORT: b'{"generation":2}', pub.STATE_GZ: next_envelope,
                        pub.SAMPLED_ASSESSMENT: pub.encoded(next_artifact)}
            git.conflict = lambda repository: repository.modify({"unrelated": b"change"})
            pub.publish_with_retry("owner/repo", head, source, contents, "publish")
        self.assertEqual(len(git.commits), 1)
        self.assertEqual(set(git.commits[0][1]), set(contents))

    def test_sampled_receipt_requires_matching_blob_and_introducing_commit(self):
        stamp = iso(self.now)
        contents = pub.encoded({"assessment": {"id": "alpha"}, "observedAt": stamp})
        sampled = {"artifactBlob": pub.blob_sha(contents), "observedMs": int(self.now.timestamp() * 1000)}
        state = {"schemaVersion": 1, "assets": {}, "baselineAt": None, "signals": [],
                 "updatedAt": stamp, pub.SAMPLED_ASSESSMENT_STATE: sampled}
        git = Git({pub.STATE_GZ: pub.prepare_state(state)[0], pub.REPORT: b"{}",
                   pub.SAMPLED_ASSESSMENT: contents})
        git.warning_receipt = ("b" * 40, stamp)
        git.report_receipt = ("a" * 40, stamp)
        for introducing, actual in [(("c" * 40, stamp), contents),
                                    (("bad-sha", stamp), contents),
                                    (("a" * 40, "invalid"), contents),
                                    (git.report_receipt, pub.encoded({"assessment": {"id": "other"},
                                                                      "observedAt": stamp}))]:
            git.sampled_receipt = introducing
            git.modify({pub.SAMPLED_ASSESSMENT: actual})
            warning, receipt = [], []
            with self.patches(git):
                pub.snapshot("owner/repo", warning, receipt)
            self.assertEqual(receipt, [])
            self.assertEqual(warning, [("b" * 40, int(self.now.timestamp() * 1000))])

    def test_sampled_budget_fallback_preserves_the_six_coin_pilot_on_retry(self):
        now = self.now - timedelta(minutes=5)
        previous = {"schemaVersion": 1, "baselineAt": None, "assets": {}, "signals": [],
                    "updatedAt": iso(now)}
        git = Git({pub.STATE: pub.encoded(previous), pub.REPORT: b"{}"})
        git.conflict = lambda repo: repo.modify({"unrelated": b"ok"})
        coverage = {"capabilities": {}, "duplicateIds": [], "duplicateSymbols": {},
                    "staleAssets": [], "pages": []}
        def build_report(rows, coverage, observations, previous, now):
            return {"observedAt": iso(now), "assets": [], "coverage": coverage}, dict(previous)
        warning = {"status": "active", "watchlist": ["a", "b", "c", "d", "e", "f"]}
        sampled = {"assessment": {"reason": "x" * 20_000}}
        with self.patches(git), \
                patch.object(pub, "collect", return_value=([{"id": "coin", "market_cap_rank": 1}], coverage)), \
                patch.object(pub, "intervals", return_value={}) as fetch, \
                patch.object(pub, "build", side_effect=build_report), \
                patch.object(pub, "MAX_COMMIT_INPUT_BYTES", 8000), \
                patch.dict(sys.modules, {"altcoin_sampled_forward": SimpleNamespace(
                    forward=lambda *a, **k: ({}, sampled)), "altcoin_forward_warning": SimpleNamespace(
                    forward=lambda *a: ({"watchlist": warning["watchlist"]}, warning))}):
            pub.run("owner/repo")
            _, _, loaded = pub.snapshot("owner/repo")
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(len(git.commits), 1)
        files = git.commits[0][1]
        self.assertEqual(json.loads(files[pub.WARNING]), warning)
        self.assertEqual(loaded[pub.WARNING_STATE]["watchlist"], warning["watchlist"])
        self.assertNotIn(pub.SAMPLED_ASSESSMENT, files)
        self.assertNotIn("artifactBlob", loaded[pub.SAMPLED_ASSESSMENT_STATE])

    def test_registry_rate_limit_and_delay_follow_primary_refresh_and_build(self):
        from spot_discovery import RateLimited
        clock = self.now
        calls = []
        data = pages(clock)
        fresh = data[0][0].copy()
        for row in data[0][:2]:
            row["last_updated"] = iso(clock - timedelta(hours=2))
        data[0][2]["last_updated"] = iso(clock - timedelta(seconds=1790))

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return clock

        def request(client, root, path, params=None, **kwargs):
            nonlocal clock
            if root != CG:
                raise TimeoutError("optional provider unavailable")
            if path == "/coins/list":
                calls.append("registry")
                clock += timedelta(seconds=22)
                client.blocked.add(CG)
                raise RateLimited("429")
            if "ids" in params:
                calls.append("refresh")
                return [] if CG in client.blocked else [fresh]
            return data[params["page"] - 1]

        def markets(client, *args, **kwargs):
            calls.append("blocked" if CG in client.blocked else "markets")
            return {}

        def primary(*args):
            calls.append("build")
            return build(*args)

        git = Git({})
        with self.patches(git), patch.object(pub.Client, "get", request), \
                patch.object(pub, "intervals", markets), patch.object(pub, "build", primary), \
                patch.object(pub, "datetime", Clock):
            pub.run("owner/repo")
        report = json.loads(git.blobs[git.trees[git.head][pub.REPORT]])
        self.assertEqual(calls, ["refresh", "markets", "build", "registry"])
        self.assertEqual(report["observedAt"], iso(self.now))
        self.assertEqual(report["coverage"]["staleAssets"], ["coin-2"])
        self.assertEqual(report["coverage"]["alternatePrices"]["marks"], {})

    def test_sampled_observer_errors_do_not_block_core_publication(self):
        state = {"schemaVersion": 1, "baselineAt": None, "assets": {}, "signals": [],
                 "updatedAt": iso(self.now - timedelta(minutes=5))}
        git = Git({pub.STATE: pub.encoded(state), pub.REPORT: b"{}"})
        coverage = {"capabilities": {}, "duplicateIds": [], "duplicateSymbols": {},
                    "staleAssets": [], "pages": []}
        report = {"observedAt": None, "assets": [], "coverage": coverage,
                  "signals": [], "signalCount": 0}

        def build_report(rows, current_coverage, observations, previous, now):
            report["observedAt"] = iso(now)
            return report, copy.deepcopy(previous)

        def fail_observer(*args, **kwargs):
            raise RuntimeError("optional observer failed")

        with self.patches(git), \
                patch.object(pub, "collect", return_value=([{"id": "coin", "market_cap_rank": 1}], coverage)), \
                patch.object(pub, "intervals", side_effect=lambda client, rows, current, **kwargs: {}), \
                patch.object(pub, "build", side_effect=build_report), \
                patch.dict(sys.modules, {"altcoin_sampled_forward":
                                         SimpleNamespace(forward=fail_observer)}):
            pub.run("owner/repo")
        committed = git.trees[git.head]
        self.assertIn(pub.REPORT, committed)
        self.assertIn(pub.STATE_GZ, committed)
        artifact = json.loads(git.blobs[committed[pub.SAMPLED_ASSESSMENT]])
        self.assertEqual(artifact["assessment"]["status"], "unavailable")

    def test_repeated_enrichment_collects_superseded_and_competing_stages(self):
        state = {"schemaVersion": 1, "baselineAt": None, "assets": {}, "updatedAt": iso(self.now),
                 "signals": [{"id": f"coin-{i}", "quote": None} for i in range(5)]}
        git = Git({pub.STATE: pub.encoded(state), pub.REPORT: b"{}"})
        with self.patches(git), patch.object(pub, "ARCHIVE_EVENTS", 2):
            for step in range(8):
                head, source, current = pub.snapshot("owner/repo")
                current["signals"][0]["quote"] = {"price": 1.23 + step}
                envelope, archives = pub.prepare_state(current)
                missing = {name: data for name, data in archives.items()
                           if name not in pub.existing_archives("owner/repo", head, archives)}
                if missing:
                    head = pub.publish_with_retry("owner/repo", head, source, missing,
                                                  "Stage discovery event archives")
                if step == 1:
                    competitor = pub.compressed([{"id": "competing-stage"}])
                    competing_name = pub.archive_name(competitor)
                    git.conflict = lambda g: g.modify({competing_name: competitor})
                head = pub.publish_with_retry("owner/repo", head, source,
                                              {pub.STATE_GZ: envelope, pub.REPORT: b"{}"},
                                              "final", deletions=(pub.STATE,) if step == 0 else (),
                                              required_archives=archives)
                _, _, restored = pub.snapshot("owner/repo")
                self.assertEqual(restored["signals"], current["signals"])
                paths = {p for p in git.trees[head] if p.startswith(pub.ARCHIVE_PREFIX)}
                self.assertEqual(paths, set(archives))
                if step == 1:
                    self.assertNotIn(competing_name, paths)
                    with self.assertRaisesRegex(ValueError, "missing staged"):
                        pub.publish_with_retry("owner/repo", head, source, {pub.REPORT: b"{}"},
                                               "competitor", required_archives={competing_name: competitor})

    def test_interrupted_staging_keeps_snapshot_and_next_publish_cleans_orphans(self):
        state = {"schemaVersion": 1, "baselineAt": None, "assets": {}, "updatedAt": iso(self.now),
                 "signals": [{"id": "old"}]}
        envelope, archives = pub.prepare_state(state)
        git = Git({pub.STATE_GZ: envelope, pub.REPORT: b"old-report", **archives})
        with self.patches(git):
            head, source, prior = pub.snapshot("owner/repo")
            abandoned = pub.compressed([{"id": "abandoned"}])
            name = pub.archive_name(abandoned)
            head = pub.publish_with_retry("owner/repo", head, source, {name: abandoned},
                                          "Stage discovery event archives")
            with patch.object(pub, "commit_files", side_effect=subprocess.CalledProcessError(1, "gh")):
                with self.assertRaises(subprocess.CalledProcessError):
                    pub.publish_with_retry("owner/repo", head, source, {pub.REPORT: b"new"},
                                           "final", required_archives={name: abandoned})
            _, current_source, current = pub.snapshot("owner/repo")
            self.assertEqual(source, current_source)
            self.assertEqual(prior, current)
            self.assertEqual(git.blobs[git.trees[git.head][pub.REPORT]], b"old-report")
            pub.publish_with_retry("owner/repo", git.head, source, {pub.REPORT: b"next"},
                                   "final", required_archives=archives)
            self.assertNotIn(name, git.trees[git.head])


if __name__ == "__main__":
    unittest.main()
