import unittest
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
from zoneinfo import ZoneInfo

import short_radar as producer
from daytrader_drawdown import (
    MAX_SNAPSHOTS, dashboard_report, history_point, input_digest,
    publish_dashboard, versioned_history,
)


REVISION = "a" * 40
VIENNA = ZoneInfo("Europe/Vienna")


def millis(value):
    return int(datetime.fromisoformat(value).replace(tzinfo=VIENNA).timestamp() * 1000)


def snapshot(at, realized="0", closed=0, position=None, fills=None):
    bar = at // 900_000 * 900_000
    bot = {
        "signal": "neutral",
        "realizedBeforeFundingUSDT": realized,
        "closedCount": closed,
        "trades": [],
    }
    if fills:
        bot["trades"] = [{"remaining": 0, "fills": fills}]
    if position is not None:
        bot["position"] = position
    return {
        "asOf": at,
        "marketTrend": {"closedAt": bar, "daytrader": bot},
    }


def open_position(at, pnl):
    return {
        "side": "long", "remaining": 0.5, "markPrice": "100",
        "observedAt": at - 60_000, "markAt": at,
        "openPnlBeforeFundingUSDT": pnl, "fills": [],
    }


def render_with_dashboard(report):
    renderer = r"""
import {daytraderRows} from './v11/okx-overview.js';
class Element {
  constructor(name) { this.name=name; this.children=[]; this.dataset={}; this.style={}; }
  append(...items) { this.children.push(...items); }
  prepend(...items) { this.children.unshift(...items); }
  querySelector(selector) {
    return selector==='small' ? this.children.find(x=>x instanceof Element&&x.name==='small')??null : null;
  }
  set textContent(value) { this._text=String(value); this.children=[]; }
  get textContent() { return (this._text||'')+this.children.map(x=>x instanceof Element?x.textContent:String(x)).join(''); }
}
globalThis.document={createElement:name=>new Element(name)};
const report=JSON.parse(await new Promise(resolve=>{
  let value='';process.stdin.setEncoding('utf8');process.stdin.on('data',x=>value+=x);
  process.stdin.on('end',()=>resolve(value));
}));
console.log(daytraderRows(report,{querySelector:()=>null}).map(x=>x.textContent).join('\\n'));
"""
    return subprocess.run(
        ["node", "--input-type=module", "-e", renderer],
        input=json.dumps(report), text=True, capture_output=True, check=True,
        cwd=Path(__file__).parents[2],
    ).stdout


def producer_snapshot():
    start = 1_800_000_000_000
    bar = producer.BAR

    def quote(stamp, bid, ask):
        return {"at": stamp + 1_000, "observedAt": stamp + 1_100,
                "bid": bid, "ask": ask}

    books = [
        quote(start, 100, 100.08),
        quote(start + bar, 101.2, 101.28),
        quote(start + 2 * bar, 102.2, 102.28),
        quote(start + 3 * bar, 101.1, 101.18),
    ]
    bot = {}
    steps = [("long", start), ("long", start + bar),
             ("long", start + 2 * bar), ("long", start + 3 * bar)]
    with patch.object(producer, "book", side_effect=books):
        for side, stamp in steps:
            producer.daytrader(bot, side, stamp)
    return {
        "asOf": steps[-1][1] + 1_200,
        "marketTrend": {"closedAt": steps[-1][1], "daytrader": bot},
    }


class DaytraderDashboardTests(unittest.TestCase):
    def test_open_valuation_and_observed_drawdown_are_distinct(self):
        first_at = millis("2026-12-03T10:00:10")
        latest_at = millis("2026-12-03T10:15:10")
        first = snapshot(first_at, "1", position=open_position(first_at, "0.5"))
        latest = snapshot(latest_at, "1", position=open_position(latest_at, "-0.25"))
        history = [
            history_point("1" * 40, first),
            history_point("2" * 40, latest),
        ]
        result = dashboard_report(latest, history)

        self.assertEqual(result["openValuation"], {
            "at": latest_at, "pnlBeforeFundingUSDT": "-0.25",
        })
        drawdown = result["observedDrawdown"]
        self.assertEqual((drawdown["status"], drawdown["usdt"]), ("available", "0.75"))
        self.assertEqual(drawdown["valuationCount"], 2)
        self.assertEqual(drawdown["largestGapMs"], 900_000)
        self.assertEqual(drawdown["firstValuationAt"], first_at)
        self.assertEqual(drawdown["lastValuationAt"], latest_at)
        self.assertEqual(drawdown["peakAt"], first_at)
        self.assertEqual(drawdown["troughAt"], latest_at)
        self.assertEqual(drawdown["sourceRevisions"], ["1" * 40, "2" * 40])

    def test_first_live_publication_keeps_zero_drawdown_and_40_second_coverage(self):
        first_at = 1_796_323_523_883
        latest_at = 1_796_323_564_760
        trades = [
            {"remaining": 0, "fills": [
                {"at": 1_796_013_095_604, "fraction": 1,
                 "pnlBeforeFundingUSDT": "0.11597565871560729"},
            ]},
            {"remaining": 0, "fills": [
                {"at": 1_796_106_617_041, "fraction": 1,
                 "pnlBeforeFundingUSDT": "-0.19824990057006256"},
            ]},
            {"remaining": 0, "fills": [
                {"at": 1_796_277_629_233, "fraction": 0.4,
                 "pnlBeforeFundingUSDT": "0.37399663509601616"},
                {"at": 1_796_279_425_491, "fraction": 0.6,
                 "pnlBeforeFundingUSDT": "-0.0766520111048798"},
            ]},
            {"remaining": 0, "fills": [
                {"at": 1_796_292_027_880, "fraction": 0.4,
                 "pnlBeforeFundingUSDT": "0.7100706093846231"},
                {"at": 1_796_294_725_734, "fraction": 0.3,
                 "pnlBeforeFundingUSDT": "0.6213434092914101"},
                {"at": 1_796_301_024_788, "fraction": 0.3,
                 "pnlBeforeFundingUSDT": "1.211558366762656"},
            ]},
            {"remaining": 0, "fills": [
                {"at": 1_796_307_324_497, "fraction": 0.4,
                 "pnlBeforeFundingUSDT": "0.5509522904158127"},
                {"at": 1_796_311_828_200, "fraction": 0.3,
                 "pnlBeforeFundingUSDT": "0.7559713776924252"},
                {"at": 1_796_318_125_348, "fraction": 0.3,
                 "pnlBeforeFundingUSDT": "0.8501751270540483"},
            ]},
        ]
        first = snapshot(first_at, "4.915141562737657", closed=5)
        latest = snapshot(latest_at, "4.915141562737657", closed=5)
        first["marketTrend"]["daytrader"]["trades"] = trades
        latest["marketTrend"]["daytrader"]["trades"] = trades
        history = [
            history_point("473c25c0dbe062509b59f63843a6f5fdbc73e2c7", first),
            history_point(
                "2422328f1db6522ffd2766a99d931da32cb3c6798a11f30b18c764086ad00787",
                latest,
            ),
        ]

        result = dashboard_report(latest, history)
        drawdown = result["observedDrawdown"]

        self.assertEqual(result["realizedBeforeFundingUSDT"], "4.99741580459211176")
        self.assertEqual((drawdown["status"], drawdown["usdt"]), ("available", "0"))
        self.assertEqual(drawdown["valuationCount"], 2)
        self.assertEqual(drawdown["largestGapMs"], 40_877)
        self.assertEqual(drawdown["firstValuationAt"], first_at)
        self.assertEqual(drawdown["lastValuationAt"], latest_at)

    def test_full_day_archive_coverage_is_distinct_from_peak_and_trough(self):
        midnight = millis("2026-12-03T00:00:00")
        peak_at = millis("2026-12-03T08:00:00")
        trough_at = millis("2026-12-03T12:00:00")
        latest_at = millis("2026-12-03T18:30:00")
        fills = [{"at": midnight, "fraction": 1, "pnlBeforeFundingUSDT": "4.9974"}]
        samples = [
            snapshot(midnight, "100", closed=1, fills=fills),
            snapshot(peak_at, "104", closed=1, fills=fills),
            snapshot(trough_at, "102.755732", closed=1, fills=fills),
            snapshot(latest_at, "104.9974", closed=1, fills=fills),
        ]
        history = [history_point(f"{index:040x}", sample)
                   for index, sample in enumerate(samples, 1)]

        result = dashboard_report(samples[-1], history)
        drawdown = result["observedDrawdown"]

        self.assertEqual(result["realizedBeforeFundingUSDT"], "4.9974")
        self.assertEqual((drawdown["status"], drawdown["usdt"]), ("available", "1.244268"))
        self.assertEqual(drawdown["firstValuationAt"], midnight)
        self.assertEqual(drawdown["lastValuationAt"], latest_at)
        self.assertEqual((drawdown["peakAt"], drawdown["troughAt"]), (peak_at, trough_at))
        self.assertEqual((drawdown["from"], drawdown["to"]), (peak_at, trough_at))

    def test_closed_trade_daily_realized_pnl_uses_vienna_fill_day(self):
        previous_day = millis("2026-12-02T23:59:50")
        current_day = millis("2026-12-03T00:00:10")
        current = snapshot(current_day, "3", closed=1, fills=[
            {"at": previous_day, "fraction": 0.5, "pnlBeforeFundingUSDT": "1"},
            {"at": current_day, "fraction": 0.5, "pnlBeforeFundingUSDT": "2"},
        ])
        result = dashboard_report(current, [])

        self.assertEqual(result["day"], "2026-12-03")
        self.assertEqual(result["realizedBeforeFundingUSDT"], "2")
        self.assertIsNone(result["openValuation"])

    def test_missing_history_is_explicitly_unavailable(self):
        at = millis("2026-12-03T10:00:10")
        current = snapshot(at, "0", position=open_position(at, "0.1"))
        result = publish_dashboard({}, None, current, REVISION)["daytraderDashboard"]

        drawdown = result["observedDrawdown"]
        self.assertEqual(drawdown["status"], "unavailable")
        self.assertIsNone(drawdown["usdt"])
        self.assertEqual(drawdown["valuationCount"], 1)
        self.assertIsNone(drawdown["largestGapMs"])
        self.assertEqual(drawdown["firstValuationAt"], at)
        self.assertEqual(drawdown["lastValuationAt"], at)
        self.assertIsNone(drawdown["peakAt"])
        self.assertIsNone(drawdown["troughAt"])

    def test_first_publication_starts_with_one_versioned_observation(self):
        at = millis("2026-12-03T10:00:10")
        current = snapshot(at, "1", position=open_position(at, "0.5"))
        result = publish_dashboard({}, "", current, REVISION)

        self.assertEqual(len(result["daytraderHistory"]), 1)
        self.assertEqual(result["daytraderHistory"][0]["revision"], REVISION)
        self.assertEqual(result["daytraderDashboard"]["observedDrawdown"]["status"], "unavailable")

    def test_malformed_same_day_history_restarts_unavailable(self):
        at = millis("2026-12-03T10:00:10")
        current = snapshot(at, "1", position=open_position(at, "0.5"))
        prior = {"daytraderHistory": [{
            "revision": "b" * 40, "asOf": at, "closedCount": None,
            "valuationAt": at, "equityUSDT": "1.5",
        }]}
        result = publish_dashboard(prior, None, current, REVISION)

        self.assertEqual(len(result["daytraderHistory"]), 1)
        self.assertEqual(result["daytraderDashboard"]["observedDrawdown"]["status"], "unavailable")

    def test_incomplete_or_untimed_closes_withhold_daily_total(self):
        at = millis("2026-12-03T10:00:10")
        known_fill = {"at": at, "fraction": 1, "pnlBeforeFundingUSDT": "1"}
        incomplete = snapshot(at, "1", closed=2, fills=[known_fill])
        incomplete["marketTrend"]["daytrader"]["trades"].append(
            {"remaining": 0, "fills": []})
        untimed = snapshot(at, "1", closed=2, fills=[
            known_fill, {"at": None, "fraction": 1, "pnlBeforeFundingUSDT": "1"},
        ])

        self.assertIsNone(dashboard_report(incomplete, [])["realizedBeforeFundingUSDT"])
        self.assertIsNone(dashboard_report(untimed, [])["realizedBeforeFundingUSDT"])

    def test_truncated_fill_journal_does_not_claim_complete_daily_pnl(self):
        at = millis("2026-12-03T10:00:10")
        current = snapshot(at, "2", closed=101, fills=[
            {"at": at, "fraction": 1, "pnlBeforeFundingUSDT": "2"},
        ])
        result = dashboard_report(current, [])

        self.assertIsNone(result["realizedBeforeFundingUSDT"])

    def test_conflicting_same_time_valuations_are_unavailable(self):
        first_at = millis("2026-12-03T10:00:10")
        first = snapshot(first_at, "1", position=open_position(first_at, "0.5"))
        conflict = snapshot(first_at + 1_000, "3", position=open_position(first_at, "-0.5"))
        history = [
            history_point("1" * 40, first),
            history_point("2" * 40, conflict),
        ]
        result = dashboard_report(conflict, history)["observedDrawdown"]

        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["reason"], "conflicting valuations")
        self.assertIsNone(result["usdt"])
        self.assertEqual(result["valuationCount"], 0)
        self.assertEqual(result["unvaluedSnapshots"], 2)
        self.assertEqual(result["sourceRevisions"], ["1" * 40, "2" * 40])

    def test_campaign_reset_and_day_change_do_not_mix_drawdown_history(self):
        first = millis("2026-12-03T10:00:10")
        second = millis("2026-12-03T10:15:10")
        after_reset = millis("2026-12-03T10:30:10")
        first_snapshot = snapshot(first, "10", closed=4, position=open_position(first, "2"))
        second_snapshot = snapshot(second, "11", closed=5, position=open_position(second, "1"))
        reset_snapshot = snapshot(after_reset, "0", closed=0, position=open_position(after_reset, "0.25"))
        history = [
            history_point("1" * 40, first_snapshot),
            history_point("2" * 40, second_snapshot),
            history_point("3" * 40, reset_snapshot),
        ]
        result = dashboard_report(reset_snapshot, history)
        self.assertEqual(result["observedDrawdown"]["status"], "unavailable")
        self.assertEqual(result["observedDrawdown"]["valuationCount"], 1)
        self.assertEqual(result["observedDrawdown"]["campaignRevision"], "3" * 40)

        tomorrow = millis("2026-12-04T00:00:10")
        next_day = snapshot(tomorrow, "0", position=open_position(tomorrow, "0.5"))
        result = dashboard_report(next_day, history + [history_point("4" * 40, next_day)])
        self.assertEqual(result["observedDrawdown"]["status"], "unavailable")
        self.assertEqual(result["observedDrawdown"]["valuationCount"], 1)

    def test_history_is_limited_and_revision_is_required(self):
        at = millis("2026-12-03T10:00:10")
        prior = {"daytraderHistory": [
            history_point(f"{number:040x}", snapshot(at + number * 60_000, closed=0))
            for number in range(MAX_SNAPSHOTS + 5)
        ]}
        current = snapshot(at + (MAX_SNAPSHOTS + 5) * 60_000)
        bounded = versioned_history(prior, None, current, REVISION)
        self.assertEqual(len(bounded), MAX_SNAPSHOTS)
        with self.assertRaisesRegex(ValueError, "lowercase SHA-1 or SHA-256"):
            versioned_history({}, None, current, "main")

    def test_repeat_publications_are_deduplicated_before_history_cap(self):
        first_at = millis("2026-12-03T10:00:10")
        last_at = millis("2026-12-03T10:30:10")
        first = snapshot(first_at, "1", position=open_position(first_at, "0.5"))
        latest = snapshot(last_at, "1", position=open_position(last_at, "-0.744268"))
        first_revision = "1" * 40
        current = {"daytraderHistory": [history_point(first_revision, first)]}

        for _ in range(100):
            current = publish_dashboard(current, "2" * 40, first)
        current = publish_dashboard(current, "3" * 40, latest)

        history = current["daytraderHistory"]
        report = current["daytraderDashboard"]["observedDrawdown"]
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["revision"], first_revision)
        self.assertEqual(
            history[-1]["revision"],
            current["daytraderProvenance"]["inputDigest"],
        )
        self.assertEqual(
            report["sourceRevisions"],
            [first_revision, current["daytraderProvenance"]["inputDigest"]],
        )
        self.assertEqual((report["status"], report["usdt"]), ("available", "1.244268"))
        self.assertEqual(report["valuationCount"], 2)
        self.assertEqual(report["largestGapMs"], 1_800_000)

    def test_publication_digest_excludes_derived_fields_and_pins_prior_revision(self):
        at = millis("2026-12-03T10:00:10")
        current = snapshot(at, "1", position=open_position(at, "0.5"))
        prior_revision = "f" * 40
        published = publish_dashboard({}, prior_revision, current)

        self.assertEqual(published["daytraderProvenance"]["priorRevision"], prior_revision)
        self.assertEqual(published["daytraderProvenance"]["inputDigest"], input_digest(current))
        self.assertEqual(published["daytraderHistory"][0]["revision"], input_digest(current))
        self.assertEqual(input_digest(published), input_digest(current))

    def test_cli_builds_single_enriched_publication_from_json_fixtures(self):
        at = millis("2026-12-03T10:00:10")
        raw = snapshot(at, "1", position=open_position(at, "0.5"))
        prior = {"asOf": at - 900_000, "marketTrend": raw["marketTrend"]}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "prior.json").write_text(json.dumps(prior))
            (root / "raw.json").write_text(json.dumps(raw))
            output = root / "publication.json"
            command = [
                sys.executable, str(Path(__file__).with_name("daytrader_drawdown.py")),
                "--prior", str(root / "prior.json"), "--prior-revision", "f" * 40,
                "--snapshot", str(root / "raw.json"), "--output", str(output),
            ]
            subprocess.run(command, check=True, capture_output=True, text=True)
            result = json.loads(output.read_text())

        self.assertEqual(result["daytraderProvenance"]["priorRevision"], "f" * 40)
        self.assertEqual(result["daytraderProvenance"]["inputDigest"], input_digest(raw))
        self.assertIn("daytraderDashboard", result)
        self.assertEqual(len(result["daytraderHistory"]), 2)

    def test_normal_publication_without_journal_does_not_invent_zero_comparison(self):
        at = millis("2026-12-03T10:00:10")
        current = snapshot(at, "0", closed=1, fills=[
            {"at": at, "fraction": 1, "pnlBeforeFundingUSDT": "0"},
        ])
        published = publish_dashboard({}, None, current, REVISION)
        comparison = published["daytraderDashboard"]["tp1ForwardComparison"]

        self.assertEqual(comparison["status"], "no_journal_yet")
        self.assertEqual(comparison["pairsBySide"], {"long": 0, "short": 0})
        self.assertEqual(comparison["openUnresolved"]["excludedTrades"], 1)
        self.assertIsNone(comparison["differenceUSDT"])
        self.assertEqual(comparison["sampleSpan"], {"from": None, "to": None})
        self.assertEqual(input_digest(published), input_digest(current))
        rendered = render_with_dashboard(published)
        self.assertIn("Noch kein Kursjournal", rendered)
        self.assertIn("TP1-Vorwärtsvergleichnicht verfügbar", rendered)
        self.assertIn("Ausgeschlossen: 1", rendered)

    def test_real_producer_comparison_survives_repeated_publication_and_renders(self):
        current = producer_snapshot()
        first = publish_dashboard({}, None, current, REVISION)
        second = publish_dashboard(first, REVISION, current, REVISION)
        comparison = second["daytraderDashboard"]["tp1ForwardComparison"]

        self.assertEqual(comparison["status"], "completed_trades")
        self.assertEqual(comparison["pairsBySide"], {"long": 1, "short": 0})
        self.assertEqual(comparison["tp1ChangedExitPairs"], 1)
        self.assertEqual(comparison["paired"], 1)
        self.assertNotEqual(comparison["differenceUSDT"], "0")
        self.assertEqual(comparison["differenceLabel"], "full-at-TP1 variant minus reference")
        self.assertIsNotNone(comparison["sampleSpan"]["from"])
        self.assertIsNotNone(comparison["sampleSpan"]["to"])
        self.assertEqual(input_digest(first), input_digest(current))
        self.assertEqual(input_digest(second), input_digest(current))

        rendered = render_with_dashboard(second)
        self.assertIn("TP1-Vorwärtsvergleich", rendered)
        self.assertIn("Paare: 1 Long / 0 Short", rendered)
        self.assertIn("Abweichender Ausstieg bei TP1: 1", rendered)
        self.assertIn("Vollausstieg bei TP1 minus gestaffelter Ausstieg", rendered)
        self.assertIn("vor Funding", rendered)
        self.assertNotIn("Ausgeschlossen:", rendered)
        self.assertIn(" Wien", rendered)

    def test_unavailable_optional_evidence_preserves_the_paper_publication(self):
        current = producer_snapshot()
        with patch("daytrader_drawdown.decision_quote_report", side_effect=ValueError("bad evidence")):
            published = publish_dashboard({}, None, current)
        self.assertEqual(published["daytraderDashboard"]["tp1ForwardComparison"],
                         {"status": "unavailable", "reason": "ValueError"})
        self.assertEqual(published["marketTrend"], current["marketTrend"])
        self.assertEqual(input_digest(published), input_digest(current))

    def test_in_memory_replay_has_no_archive_identity(self):
        from btc_daytrader_decision_quote_replay import build_report, calculate_report
        current = producer_snapshot()
        memory = calculate_report(current)
        archived = build_report(current, REVISION, "f" * 64)
        self.assertEqual(archived.pop("revision"), REVISION)
        self.assertEqual(archived.pop("inputSha256"), "f" * 64)
        self.assertEqual(archived, memory)

    def test_summary_includes_replay_level_exclusions(self):
        current = producer_snapshot()
        current["marketTrend"]["daytrader"]["trades"][0]["fills"] = []

        comparison = publish_dashboard({}, None, current, REVISION)[
            "daytraderDashboard"]["tp1ForwardComparison"]

        self.assertEqual(comparison["openUnresolved"]["excludedTrades"], 1)
        self.assertEqual(comparison["exclusions"]["incomplete_archived_fill_path"], 1)
        self.assertIsNone(comparison["differenceUSDT"])

    def test_workflow_prepares_pinned_fixture_before_one_atomic_branch_update(self):
        workflow = (Path(__file__).parents[2] / ".github/workflows/short-radar.yml").read_text()
        publish = workflow.split("          publish() {", 1)[1].split(
            "          wait_for_exits() {", 1)[0]

        publisher = 'python scripts/research/publish_radar_sample.py "$api" <<<"$payload"'
        self.assertEqual(publish.count(publisher), 1)
        self.assertNotIn('gh api -X PUT', publish)
        self.assertLess(publish.index("daytrader_drawdown.py"), publish.index("payload=$(jq"))
        self.assertLess(publish.index("payload=$(jq"), publish.index(publisher))
        self.assertIn('--prior prior.json', publish)
        self.assertIn('--prior-revision "$(cat prior-commit-sha)"', publish)
        self.assertIn('--snapshot report.json', publish)
        self.assertIn('--output report.json', publish)
        self.assertIn('expected=$(cat prior.sha)', publish)
        self.assertIn('if [[ "$current" != "$expected" ]]', publish)
        self.assertIn('--arg sha "$expected"', publish)
        self.assertIn('--rawfile report report.json', publish)
        self.assertIn("{branch:$branch", publish)
        self.assertIn("content:($report|@base64)", publish)
        self.assertIn('{sha:$sha}', publish)


if __name__ == "__main__":
    unittest.main()
