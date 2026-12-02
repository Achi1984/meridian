import copy
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "research"))
from spot_discovery import build, iso

NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)


def row(ident, rank, now, price=10, volume=100, change=1, **extra):
    return {"id": ident, "symbol": ident, "name": ident, "market_cap_rank": rank,
            "last_updated": iso(now), "_pageObservedAt": iso(now), "_page": 1,
            "current_price": price, "total_volume": volume, "market_cap": 1000,
            "price_change_percentage_24h": change, **extra}


def scan(rows, now, state=None, complete=True, observations=None):
    rows = list(rows)
    if complete:
        occupied = {item["market_cap_rank"] for item in rows}
        free = [rank for rank in range(1, 1001) if rank not in occupied]
        rows.extend(row(f"fixture-rank-{index}", rank, now)
                    for index, rank in enumerate(free, 1))
        for item in rows:
            item["_page"] = (item["market_cap_rank"] - 1) // 250 + 1
            item["_pageObservedAt"] = iso(now)
        pages = [{"page": page, "status": "ok", "expectedCount": 250, "count": 250,
                  "received": 250, "accepted": 250, "error": None, "schemaDiagnostic": None,
                  "observedAt": iso(now)} for page in range(1, 5)]
    else:
        pages = [{"page": 1, "status": "ok"}]
    coverage = {"status": "complete" if complete else "partial", "staleAssets": [],
                "duplicateIds": [], "pages": pages}
    return build(rows, coverage, observations or {}, state, now)


class EventTests(unittest.TestCase):
    def test_closed_bar_quote_uses_observed_venue(self):
        _, state = scan([row("old", 1, NOW)], NOW)
        detected = NOW + timedelta(minutes=5)
        _, state = scan([row("new", 1, detected)], detected, state)
        observed = detected + timedelta(minutes=5)
        observation = {"market": {"exchange": "okx", "symbol": "N-USDT", "quote": "USDT",
                                  "observedAt": iso(observed)},
                       "fiveMinute": {"endAt": iso(observed), "closeQuote": 4.5}}
        report, _ = scan([], observed, state, complete=False, observations={"new": observation})
        self.assertEqual(report["signals"][0]["quote"],
                         {"price": 4.5, "currency": "USDT", "source": "okx_closed_5m"})
        self.assertEqual(report["signals"][0]["detectedAt"], iso(detected))

    def test_established_rank_350_breakout_is_neutral_and_deduplicated(self):
        state = None
        for day in range(3):
            now = NOW + timedelta(days=day)
            rows = [row("bitcoin", 1, now, change=0),
                    row("candidate", 350 if day == 2 else 400, now,
                        price=12 if day == 2 else 10, volume=200 if day == 2 else 100,
                        change=5 if day == 2 else 1)]
            report, state = scan(rows, now, state)
        candidate = next(asset for asset in report["assets"] if asset["id"] == "candidate")
        self.assertEqual(candidate["classification"], "neutral")
        self.assertEqual(candidate["classificationReason"], "liquidity_unavailable")
        event = report["signals"][0]
        self.assertEqual((event["type"], event["rank"]), ("breakout", 350))
        self.assertEqual(event["detectionCriteria"]["rankMovement"], 50)
        self.assertIsNone(event["market"])
        self.assertEqual(event["marketReason"], "no_verified_market")
        self.assertEqual(event["quoteReason"], "no_closed_candle")
        self.assertEqual(state["watchlist"]["candidate"]["eventId"], event["eventId"])
        report, state = scan(rows, now, json.loads(json.dumps(state)))
        self.assertEqual(len(report["signals"]), 1)

    def test_new_reentry_partial_dropout_and_later_quote(self):
        _, state = scan([row("old", 350, NOW)], NOW)
        later = NOW + timedelta(minutes=5)
        report, state = scan([row("new", 350, later)], later, state, complete=False)
        self.assertEqual(report["assets"][0]["entry"], "unknown")
        self.assertEqual(report["signals"], [])
        _, state = scan([], later + timedelta(seconds=30), state, complete=False)
        confirmed = later + timedelta(minutes=1)
        report, state = scan([row("new", 600, confirmed)], confirmed, state)
        event = copy.deepcopy(report["signals"][0])
        self.assertEqual(event["type"], "new")
        self.assertEqual(event["rank"], 350)
        self.assertEqual(event["detectedAt"], iso(later))
        self.assertEqual(event["detectionCriteria"]["confirmedAt"], iso(confirmed))
        quote_time = later + timedelta(minutes=5)
        observation = {"market": {"exchange": "binance", "symbol": "NUSDT", "quote": "USDT",
                                  "observedAt": iso(quote_time)},
                       "quote": {"price": 4.5, "currency": "USDT", "observedAt": iso(quote_time),
                                 "source": "binance-ticker-price"}}
        report, state = scan([], quote_time, json.loads(json.dumps(state)), complete=False,
                             observations={"new": observation})
        updated = report["signals"][0]
        for key in ("eventId", "rank", "rankObservedAt", "detectedAt", "detectionCriteria"):
            self.assertEqual(updated[key], event[key])
        self.assertEqual(updated["quoteAt"], iso(quote_time))
        self.assertEqual(updated["quote"]["price"], 4.5)
        self.assertEqual(updated["market"]["symbol"], "NUSDT")
        scan_time = quote_time + timedelta(minutes=5)
        _, state = scan([row("old", 350, scan_time)], scan_time, state)
        scan_time += timedelta(minutes=5)
        report, state = scan([row("new", 600, scan_time)], scan_time, state)
        self.assertEqual([s["type"] for s in report["signals"]], ["new", "reentry", "reentry"])
        self.assertEqual(report["signals"][-1]["rank"], 600)
        self.assertNotEqual(report["signals"][-1]["eventId"], event["eventId"])
        self.assertEqual(report["signals"][0]["rank"], 350)

    def test_partial_page_breakout_is_emitted_once(self):
        state = None
        for day in range(2):
            now = NOW + timedelta(days=day)
            _, state = scan([row("bitcoin", 1, now, change=0), row("candidate", 400, now)], now, state)
        now = NOW + timedelta(days=2)
        rows = [row("bitcoin", 1, now, change=0), row("candidate", 350, now, price=12, volume=200, change=5)]
        report, state = scan(rows, now, state, complete=False)
        self.assertEqual(report["signals"][0]["type"], "breakout")
        original = copy.deepcopy(report["signals"][0])
        report, state = scan(rows, now, state, complete=True)
        self.assertEqual(report["signals"], [original])

    def test_untrusted_or_stale_quote_is_not_enrichment(self):
        _, state = scan([row("old", 1, NOW)], NOW)
        later = NOW + timedelta(minutes=5)
        _, state = scan([row("new", 350, later)], later, state)
        market = {"exchange": "binance", "symbol": "NUSDT", "quote": "USDT",
                  "observedAt": iso(later - timedelta(hours=73))}
        quote = {"price": 4.5, "currency": "USDT", "observedAt": iso(later),
                 "source": "binance-ticker-price"}
        report, state = scan([], later, state, complete=False,
                             observations={"new": {"market": market, "quote": quote}})
        self.assertIsNone(report["signals"][0]["quote"])
        market["observedAt"] = iso(later - timedelta(hours=71))
        quote["currency"] = "USD"
        report, state = scan([], later, state, complete=False,
                             observations={"new": {"market": market, "quote": quote}})
        self.assertEqual(report["signals"][0]["marketStatus"], "verified")
        self.assertEqual(report["signals"][0]["quoteStatus"], "unknown")
        quote["currency"] = "USDT"
        quote["observedAt"] = iso(later + timedelta(seconds=1))
        report, _ = scan([], later, state, complete=False,
                         observations={"new": {"market": market, "quote": quote}})
        self.assertIsNone(report["signals"][0]["quote"])

    def test_complete_absence_ends_unconfirmed_appearance(self):
        _, state = scan([row("old", 1, NOW)], NOW)
        first = NOW + timedelta(minutes=5)
        _, state = scan([row("new", 350, first)], first, state, complete=False)
        absent = first + timedelta(minutes=5)
        _, state = scan([row("old", 1, absent)], absent, state)
        later = absent + timedelta(minutes=5)
        report, _ = scan([row("new", 600, later)], later, state)
        event = report["signals"][0]
        self.assertEqual((event["type"], event["rank"], event["detectedAt"]), ("new", 600, iso(later)))

    def test_changed_market_invalidates_previous_quote(self):
        _, state = scan([row("old", 1, NOW)], NOW)
        later = NOW + timedelta(minutes=5)
        _, state = scan([row("new", 350, later)], later, state)
        first = {"market": {"exchange": "binance", "symbol": "NUSDT", "quote": "USDT",
                            "observedAt": iso(later)},
                 "quote": {"price": 4.5, "currency": "USDT", "observedAt": iso(later),
                           "source": "binance-ticker-price"}}
        _, state = scan([], later, state, complete=False, observations={"new": first})
        next_time = later + timedelta(minutes=1)
        second = {"market": {"exchange": "binance", "symbol": "NEWUSDT", "quote": "USDT",
                             "observedAt": iso(next_time)}}
        report, state = scan([], next_time, state, complete=False, observations={"new": second})
        event = report["signals"][0]
        self.assertEqual(event["market"]["symbol"], "NEWUSDT")
        self.assertIsNone(event["quote"])
        self.assertEqual(event["quoteReason"], "market_changed")
        report, _ = scan([], next_time, state, complete=False, observations={"new": first})
        self.assertIsNone(report["signals"][0]["quote"])
        self.assertEqual(report["signals"][0]["market"]["symbol"], "NEWUSDT")

    def test_pre_detection_ticker_and_candle_are_not_attached(self):
        _, state = scan([row("old", 1, NOW)], NOW)
        detected = NOW + timedelta(minutes=5)
        _, state = scan([row("new", 350, detected)], detected, state)
        market = {"exchange": "binance", "symbol": "NUSDT", "quote": "USDT",
                  "observedAt": iso(detected)}
        observation = {"market": market,
                       "quote": {"price": 4.5, "currency": "USDT",
                                 "observedAt": iso(detected - timedelta(seconds=1)),
                                 "source": "binance-ticker-price"},
                       "fiveMinute": {"endAt": iso(detected - timedelta(minutes=1)), "closeQuote": 4}}
        report, state = scan([], detected, state, complete=False, observations={"new": observation})
        self.assertIsNone(report["signals"][0]["quote"])
        self.assertEqual(report["signals"][0]["quoteStatus"], "unknown")
        observed = detected + timedelta(minutes=1)
        observation["quote"]["observedAt"] = iso(observed)
        report, _ = scan([], observed, state, complete=False, observations={"new": observation})
        self.assertEqual(report["signals"][0]["quoteAt"], iso(observed))
        self.assertEqual(report["signals"][0]["quote"]["price"], 4.5)

    def test_untrusted_listing_evidence_is_unknown(self):
        _, state = scan([row("old", 1, NOW)], NOW)
        now = NOW + timedelta(days=1)
        evidence = {"status": "verified", "listedAt": iso(NOW), "observedAt": iso(now),
                    "source": "independent-listing-source"}
        new = row("listing", 350, now, listingEvidence=evidence)
        report, state = scan([new], now, state, complete=False)
        self.assertEqual(report["assets"][0]["entry"], "unknown")
        self.assertEqual(report["signals"], [])
        self.assertEqual(report["coverage"]["listingReason"], "independent_listing_source_unavailable")
        report, state = scan([new], now, state)
        self.assertEqual(next(asset for asset in report["assets"] if asset["id"] == "listing")["entry"], "new")
        self.assertEqual([s["type"] for s in report["signals"]], ["new"])
        missing = row("unknown", 351, now, listingEvidence={**evidence, "listedAt": iso(now + timedelta(days=1))})
        report, _ = scan([missing], now, state, complete=False)
        self.assertIsNone(report["assets"][0]["listingAt"])
        self.assertEqual(report["assets"][0]["listingStatus"], "unknown")

    def test_legacy_pending_survives_dropout_without_invented_rank(self):
        state = {"schemaVersion": 1, "baselineAt": iso(NOW), "assets": {
            "lost": {"absent": False, "history": [], "pending": {"type": "new", "detectedAt": iso(NOW)}}},
            "signals": [], "firstSeen": {"lost": iso(NOW)}}
        report, state = scan([], NOW + timedelta(minutes=1), state, complete=False)
        event = report["signals"][0]
        self.assertIsNone(event["rank"])
        self.assertEqual(event["detectionCriteria"]["rankReason"], "legacy_rank_not_recorded")
        report, _ = scan([], NOW + timedelta(minutes=2), state, complete=False)
        self.assertEqual(len(report["signals"]), 1)

    def test_watchlist_bounded_and_expires(self):
        _, state = scan([row("old", 1, NOW)], NOW)
        now = NOW + timedelta(minutes=1)
        rows = [row(f"new-{i}", i + 1, now) for i in range(150)]
        _, state = scan(rows, now, state)
        self.assertEqual(len(state["watchlist"]), 100)
        _, state = scan([], now + timedelta(days=8), state, complete=False)
        self.assertEqual(state["watchlist"], {})


if __name__ == "__main__":
    unittest.main()
