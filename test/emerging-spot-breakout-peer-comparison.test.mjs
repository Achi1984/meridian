import {test} from "node:test";
import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {readFile} from "node:fs/promises";
import {compareBreakoutPeers} from "../scripts/emerging-spot-paper/peer-comparison.mjs";

const DAY = 86_400_000;
const baseAt = Date.parse("2026-01-01T00:00:00Z");
function asset(id, rank, price, observedAt, {fresh = true} = {}) {
  return {
    id, rank, fresh, observedAt: new Date(observedAt).toISOString(),
    metrics: {priceUsd: price}
  };
}

function breakout(eventId, id, rank, detectedAt) {
  return {eventId, id, type: "breakout", rank,
    detectedAt: new Date(detectedAt).toISOString()};
}

function snapshot(index, at, {
  signalPrice = 100, peerPrice = 100, signalRank = 105, peerERank = 105,
  includePeerE = true, signals = [], complete = true, stalePeerD = false,
  concurrentRank = 105,
  staleSignal = false
} = {}) {
  const assets = [
    asset("signal", signalRank, signalPrice, at, {fresh: !staleSignal}),
    asset("peer-a", 103, peerPrice, at),
    asset("peer-b", 104, peerPrice, at),
    asset("peer-c", 106, peerPrice, at),
    asset("peer-d", 107, peerPrice, at, {fresh: !stalePeerD}),
    ...(includePeerE ? [asset("peer-e", peerERank, peerPrice, at)] : []),
    asset("concurrent", concurrentRank, peerPrice, at)
  ];
  return {
    discoveryPin: {commitSha: String(index).padStart(40, "0"), blobSha: "a".repeat(40)},
    discovery: {
      observedAt: new Date(at).toISOString(),
      coverage: {status: complete ? "complete" : "partial",
        rankCoverage: {status: complete ? "complete" : "partial"}},
      assets,
      signals,
      signalCount: signals.length
    }
  };
}

function syntheticInput() {
  const signalEvent = breakout("event-signal", "signal", 105, baseAt);
  const concurrentEvent = breakout("event-concurrent", "concurrent", 105, baseAt);
  return {
    schemaVersion: 1,
    branch: "paper-dashboard-data",
    snapshots: [
      snapshot(1, baseAt, {signals: [signalEvent, concurrentEvent]}),
      snapshot(2, baseAt + DAY + 5 * 60 * 60_000, {
        signalPrice: 130, peerPrice: 120, signalRank: 102, peerERank: 108,
        signals: [signalEvent, concurrentEvent]
      }),
      snapshot(3, baseAt + DAY + 7 * 60 * 60_000, {
        signalPrice: 130, peerPrice: 120, signalRank: 102, peerERank: 108,
        signals: [signalEvent, concurrentEvent]
      }),
      snapshot(4, baseAt + 2 * DAY, {
        signalPrice: 135, peerPrice: 125, includePeerE: false,
        signalRank: 101, signals: [signalEvent, concurrentEvent]
      })
    ]
  };
}

test("freezes nearest fresh peers, pairs the broad rally, tracks dropout, and leaves young horizons immature", () => {
  const result = compareBreakoutPeers(syntheticInput());
  assert.equal(result.breakoutEventCount, 2);
  assert.equal(result.selectedEventCount, 2);
  const event = result.events.find(row => row.eventId === "event-signal");
  assert.equal(event.eventId, "event-signal");
  assert.deepEqual(event.selectedPeers.map(peer => peer.id),
    ["peer-e", "peer-b", "peer-c", "peer-a", "peer-d"]);
  assert.deepEqual(event.contemporaneousBreakoutAssetIds, ["concurrent"]);
  assert.equal(event.selectedPeers.length, result.selection.peerGroupSize);

  const oneDay = event.horizons.find(horizon => horizon.days === 1);
  assert.equal(oneDay.status, "paired");
  assert.ok(Math.abs(oneDay.signalReturnPct - 30) < 1e-10);
  assert.ok(Math.abs(oneDay.meanPeerReturnPct - 20) < 1e-10);
  assert.ok(Math.abs(oneDay.differencePctPoints - 10) < 1e-10);
  assert.equal(result.horizons[0].pairedSampleSize, 2);
  assert.equal(result.horizons[0].pairedPeerPairCount, 10);
  const peerTracking = event.assetTracking.find(row => row.canonicalAssetId === "peer-e");
  assert.deepEqual(peerTracking.rankHistory.map(row => row.rank), [105, 108]);
  assert.equal(peerTracking.confirmedDropouts.length, 1);

  assert.equal(event.horizons.find(horizon => horizon.days === 7).status, "immature");
  assert.equal(event.horizons.find(horizon => horizon.days === 30).status, "immature");
  assert.equal(result.comparisonType, "gross USD price change; separate from forward-paper PnL");
});

test("incomplete coverage, stale entry prices and truncated signal history are not classified", () => {
  const event = breakout("event-signal", "signal", 105, baseAt);
  const incompleteCoverage = snapshot(1, baseAt, {
    signals: [event], complete: false
  });
  const stalePrice = snapshot(2, baseAt + 1_000, {
    signals: [breakout("event-stale", "signal", 105, baseAt + 1_000)],
    staleSignal: true
  });
  const truncated = snapshot(3, baseAt + 2_000, {
    signals: [breakout("event-truncated", "signal", 105, baseAt + 2_000)]
  });
  truncated.discovery.signalCount = 2;
  const result = compareBreakoutPeers({
    snapshots: [incompleteCoverage, stalePrice, truncated]
  });
  assert.deepEqual(result.excludedEvents.map(row => row.reason), [
    "rank_coverage_incomplete", "signal_price_missing_or_stale", "signal_history_truncated"
  ]);
  assert.equal(result.selectedEventCount, 0);
  assert.equal(result.horizons[0].pairedSampleSize, 0);
  assert.equal(result.horizons[0].status, "no_selected_events");
  assert.equal(result.horizons[0].selectionIncompleteEventCount, 3);
});

test("a missing frozen peer price makes the mature event incomplete without replacement", () => {
  const event = breakout("event-signal", "signal", 105, baseAt);
  const result = compareBreakoutPeers({
    snapshots: [
      snapshot(1, baseAt, {signals: [event], concurrentRank: 120}),
      snapshot(2, baseAt + DAY + 2 * 60 * 60_000, {
        signalPrice: 110, peerPrice: 110, stalePeerD: true, concurrentRank: 120
      }),
      snapshot(3, baseAt + DAY + 7 * 60 * 60_000, {
        signalPrice: 110, peerPrice: 110, stalePeerD: true, concurrentRank: 120
      })
    ]
  });
  const oneDay = result.events[0].horizons.find(horizon => horizon.days === 1);
  assert.equal(oneDay.mature, true);
  assert.equal(oneDay.paired, false);
  assert.deepEqual(oneDay.missingAssetIds, ["peer-d"]);
  assert.equal(result.horizons[0].pairedSampleSize, 0);
  assert.equal(result.horizons[0].incompleteEventCount, 1);
  assert.equal(result.horizons[0].missingObservationCount, 1);
});

test("future signals and duplicate canonical assets cannot enter a peer comparison", () => {
  const future = snapshot(1, baseAt, {
    signals: [breakout("future-event", "signal", 105, baseAt + 1)]
  });
  assert.throws(() => compareBreakoutPeers({snapshots: [future]}),
    /INVALID_OR_FUTURE_BREAKOUT_EVENT/);

  const signal = breakout("event-signal", "signal", 105, baseAt);
  const concurrent = breakout("event-concurrent", "concurrent", 105, baseAt);
  const duplicate = snapshot(2, baseAt, {signals: [signal, concurrent]});
  duplicate.discovery.assets.push(asset("peer-a", 102, 100, baseAt));
  const result = compareBreakoutPeers({snapshots: [duplicate]});
  assert.ok(result.events.every(event => event.status === "incomplete"));
  assert.ok(result.events.every(event => event.excludedAssets.some(row =>
    row.reason === "duplicate_canonical_asset_id")));
});

test("duplicate IDs during later tracking are reported as identity issues, not dropouts", () => {
  const event = breakout("event-signal", "signal", 105, baseAt);
  const ambiguous = snapshot(2, baseAt + DAY + 2 * 60 * 60_000, {
    signalPrice: 110, peerPrice: 110, concurrentRank: 120
  });
  ambiguous.discovery.assets.push(asset("peer-e", 108, 110, baseAt + DAY + 2 * 60 * 60_000));
  const result = compareBreakoutPeers({
    snapshots: [
      snapshot(1, baseAt, {signals: [event], concurrentRank: 120}),
      ambiguous,
      snapshot(3, baseAt + DAY + 5 * 60 * 60_000, {
        signalPrice: 110, peerPrice: 110, concurrentRank: 120
      }),
      snapshot(4, baseAt + DAY + 7 * 60 * 60_000, {
        signalPrice: 110, peerPrice: 110, concurrentRank: 120
      })
    ]
  });
  const peer = result.events[0].assetTracking.find(row => row.canonicalAssetId === "peer-e");
  assert.equal(peer.identityDataIssues.length, 1);
  assert.deepEqual(peer.unconfirmedAbsences, []);
  assert.deepEqual(peer.confirmedDropouts, []);
  assert.equal(peer.trackingStatus, "present");
  assert.equal(result.events[0].horizons[0].paired, true);
});

test("the pinned recent window reproduces a truthful zero-event result", () => {
  const reproduced = execFileSync(process.execPath, [
    "research/run-emerging-spot-breakout-peer-comparison.mjs"
  ], {encoding: "utf8"});
  const saved = readFile(
    "research/results/emerging-spot-breakout-peer-comparison.json", "utf8");
  return saved.then(contents => {
    assert.equal(reproduced, contents);
    const report = JSON.parse(reproduced);
    assert.equal(report.window.snapshots, 4);
    assert.equal(report.breakoutEventCount, 0);
    assert.equal(report.selectedEventCount, 0);
    assert.ok(report.horizons.every(horizon => horizon.pairedSampleSize === 0));
    assert.ok(report.horizons.every(horizon => horizon.status === "no_events"));
    assert.ok(report.horizons.every(horizon => horizon.archiveWindowMature === false));
    assert.ok(report.coverage.every(row => row.signalCount === 0));
    assert.ok(report.coverage.every(row => row.bands["101-500"].freshUsdPrices > 0));
  });
});

test("horizon excludes prices published after its cutoff and a re-entry ends an older dropout", () => {
  const opening = snapshot(1, baseAt, {signals: [breakout("s", "signal", 105, baseAt)], concurrentRank: 120});
  const cutoff = baseAt + DAY + 6 * 3_600_000;
  const late = snapshot(5, cutoff + 60_000, {concurrentRank: 120});
  for (const asset of late.discovery.assets) asset.observedAt = new Date(cutoff).toISOString();
  const snapshots = [opening, snapshot(2, baseAt + 3_600_000, {includePeerE: false}),
    snapshot(3, baseAt + 2 * 3_600_000), late,
    snapshot(6, cutoff + 120_000, {includePeerE: false, complete: false})];
  const event = compareBreakoutPeers({snapshots}).events[0];
  const observed = event.horizons[0].observations.find(asset => asset.id === "peer-e");
  assert.equal(observed.status, "no_fresh_price_within_tolerance");
  assert.equal(event.assetTracking.find(asset => asset.canonicalAssetId === "peer-e").trackingStatus,
    "absence_unconfirmed");
  assert.equal(event.horizons[0].paired, false);
});
