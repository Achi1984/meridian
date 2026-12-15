import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {createForwardState, advanceForwardPaper} from '../scripts/emerging-spot-paper/forward.mjs';
import {encodeRecordedDepthArchive} from '../scripts/emerging-spot-paper/recorded-replay.mjs';
import {execFileSync} from 'node:child_process';
import {loadRecordedInput, replayRecorded, replayRecordedFile} from '../scripts/emerging-spot-paper/recorded.mjs';

const DAY = 86_400_000;
const sha = char => char.repeat(40);
const signalId = 'discovery-' + 'a'.repeat(64);
const baseAt = Date.parse('2026-01-01T00:00:00.000Z');

function pin(commitSha, committedAt, file = 'snapshot.json.gz') {
  return {commitSha, committedAt: new Date(committedAt).toISOString(),
    blobSha: sha('b'), sha256: 'c'.repeat(64), file};
}

function reportPair(index, at, {assets = [], signals = [], signalCount = signals.length,
  discoveryCommitAt = at + 2_000, paperGeneratedAt = at + 3_000,
  paperCommitAt = at + 3_000, counts = {detected: 0, awaitingQuote: 0, paperOpened: 0, pendingExit: 0},
  depthObservations, depthPin} = {}) {
  const commit = value => value.toString(16).padStart(40, '0').slice(-40);
  const discoverySha = commit(index);
  const paperSha = commit(index + 4);
  const discovery = {
    schemaVersion: 1,
    observedAt: new Date(at).toISOString(),
    coverage: {status: 'partial', rankCoverage: {status: 'partial'}},
    assets,
    signals,
    signalCount
  };
  const arms = Object.fromEntries(['hold7', 'hold30', 'hold90', 'trend'].map(policy => [policy, {
    currency: 'USDC', open: 0, closed: 0
  }]));
  const paper = {
    schema: 'EMERGING_SPOT_PAPER_FORWARD_V2',
    generatedAt: paperGeneratedAt,
    settlementCurrency: 'USDC',
    source: {generation: discoverySha, observedAt: at, status: 'partial'},
    counts,
    arms,
    costPolicy: {id: 'EMERGING_SPOT_MODELED_TAKER_FEE_V1', version: 1,
      feeBpsPerSide: 20, status: 'modeled_unverified'},
    lastSnapshotGeneration: discoverySha
  };
  const row = {
    discoveryPin: pin(discoverySha, discoveryCommitAt),
    paperPin: pin(paperSha, paperCommitAt),
    discovery,
    paper
  };
  if (depthObservations) row.depthObservations = depthObservations;
  if (depthPin) row.depthPin = depthPin;
  return row;
}

function event(detectedAt = baseAt) {
  return {
    version: 1, eventId: signalId, id: 'asset-a', type: 'new', rank: 501, band: 'top1000',
    detectedAt: new Date(detectedAt).toISOString(),
    assetIdentity: {provider: 'coingecko', id: 'asset-a'},
    detectionCriteria: {entry: 'new'}
  };
}

function depthObservation(sourceTime = baseAt + 1_500) {
  const market = 'ASSET-USDC';
  return {
    eventId: signalId,
    canonicalAssetId: 'asset-a',
    venue: 'okx-eea',
    identitySource: 'coingecko-okx-ticker',
    market,
    base: 'ASSET',
    quoteCurrency: 'USDC',
    status: 'active',
    marketMapping: {
      provider: 'coingecko',
      canonicalAssetId: 'asset-a',
      venue: 'okx-eea',
      instrument: market,
      base: 'ASSET',
      quoteCurrency: 'USDC',
      identitySource: 'coingecko-okx-ticker',
      observedAt: sourceTime - 100,
      regionalAvailability: 'public_eea_instrument_live',
      accountEligibility: 'unverified'
    },
    sourceTime,
    receivedAt: sourceTime + 100,
    tickSize: 0.01,
    stepSize: 0.01,
    minimumQuantity: 0.01,
    feeTreatment: {
      policy: 'EMERGING_SPOT_MODELED_TAKER_FEE_V1',
      version: 1,
      feeBpsPerSide: 20,
      status: 'modeled_unverified',
      currency: 'USDC'
    },
    bids: [[9.9, 100]],
    asks: [[10, 100]]
  };
}

function input(snapshots) {
  return {schemaVersion: 1, branch: 'paper-dashboard-data', snapshots};
}

test('recorded CLI reproduces the pinned real short interval and computes coverage from input', async () => {
  const args = ['research/data/emerging-spot-recorded/manifest.json'];
  const result = JSON.parse(execFileSync(process.execPath, [
    'scripts/emerging-spot-paper/run.mjs', '--recorded', ...args
  ], {encoding: 'utf8'}));
  const saved = await readFile('research/results/emerging-spot-holding-recorded-replay.json', 'utf8');
  const reproduced = execFileSync(process.execPath, [
    'research/run-emerging-spot-holding-replay.mjs', '--recorded', ...args
  ], {encoding: 'utf8'});
  assert.equal(reproduced, saved);
  assert.equal(result.source, 'recorded-paper-dashboard-data');
  assert.equal(result.window.snapshots, 4);
  assert.ok(result.window.durationHours > 1 && result.window.durationHours < 2);
  assert.deepEqual(result.coverage.map(row => row.emergingBandInsufficientHistory), [899, 899, 899, 899]);
  assert.deepEqual(result.coverage.map(row => row.signalCount), [0, 0, 0, 0]);
  assert.deepEqual(result.coverage.map(row => row.depthObservationCount), [0, 0, 0, 0]);
  assert.ok(result.coverage.some(row => row.droppedOutAssetCount > 0));
  assert.equal(result.depthEvidence, 'no_depth_archive_no_fills');
  assert.equal(result.historicalEvidence.horizons[7].status, 'insufficient_evidence');
  for (const arm of Object.values(result.arms)) {
    assert.equal(arm.pairedEntryCount, 0);
    assert.equal(arm.maturePairedCount, 0);
    assert.equal(arm.realizedNetProceeds, 0);
  }

  const directory = await mkdtemp(path.join(tmpdir(), 'meridian-recorded-details-'));
  try {
    const detailsPath = path.join(directory, 'details.jsonl');
    execFileSync(process.execPath, [
      'scripts/emerging-spot-paper/run.mjs', '--recorded', ...args,
      '--details-jsonl', detailsPath
    ]);
    const details = (await readFile(detailsPath, 'utf8')).trim().split('\n')
      .map(line => JSON.parse(line));
    assert.equal(details.length, 4);
    assert.ok(details.every(row => row.type === 'coverage'));
  } finally {
    await rm(directory, {recursive: true, force: true});
  }
});

test('recorded signal without contemporaneous depth remains excluded and survives universe dropout', () => {
  const first = reportPair(1, baseAt, {
    assets: [{id: 'asset-a', rank: 501, emerging: 'insufficient_history'}],
    signals: [event()],
    counts: {detected: 1, awaitingQuote: 1, paperOpened: 0, pendingExit: 0}
  });
  const second = reportPair(2, baseAt + DAY, {
    assets: [{id: 'asset-b', rank: 502, emerging: 'insufficient_history'}],
    signals: [event()],
    counts: {detected: 1, awaitingQuote: 1, paperOpened: 0, pendingExit: 0}
  });
  const result = replayRecorded(input([first, second]));
  assert.equal(result.historicalEvidence.status, 'recorded_window');
  assert.deepEqual(result.coverage[1].droppedOutAssets, ['asset-a']);
  assert.equal(result.excludedEvents.length, 1);
  assert.equal(result.excludedEvents[0].reason, 'no_verified_okx_usdc_market');
  for (const arm of Object.values(result.arms)) {
    assert.equal(arm.pairedEntryCount, 0);
    assert.deepEqual(arm.openPositions, []);
  }
});

test('commit-pinned contemporaneous depth produces the same paired entries without implying maturity', () => {
  const row = reportPair(1, baseAt, {
    assets: [{id: 'asset-a', rank: 501, emerging: 'insufficient_history'}],
    signals: [event()],
    counts: {detected: 1, awaitingQuote: 0, paperOpened: 1, pendingExit: 0}
  });
  row.depthPin = pin(sha('5'), baseAt + 2_000);
  row.depthObservations = [depthObservation()];
  for (const arm of Object.values(row.paper.arms)) arm.open = 1;
  const result = replayRecorded(input([row]));
  for (const arm of Object.values(result.arms)) {
    assert.equal(arm.pairedEntryCount, 1);
    assert.equal(arm.maturePairedCount, 0);
    assert.equal(arm.openPositions.length, 1);
    assert.equal(arm.unpricedCases.length, 0);
  }
  assert.equal(result.historicalEvidence.horizons[7].status, 'insufficient_evidence');
});

test('recorded mode rejects future discovery events and depth', () => {
  const futureSignal = reportPair(1, baseAt, {
    signals: [event(baseAt + 1)]
  });
  assert.throws(() => replayRecorded(input([futureSignal])), /FUTURE_DISCOVERY_EVENT/);

  const futureDepth = reportPair(1, baseAt, {
    signals: [event()],
    depthPin: pin(sha('5'), baseAt + 2_000),
    depthObservations: [depthObservation(baseAt + 4_000)]
  });
  assert.throws(() => replayRecorded(input([futureDepth])), /FUTURE_DEPTH_OBSERVATION/);
});

test('discovery Git commit timestamps allow only the same second of precision', () => {
  const sameSecond = reportPair(1, baseAt + 999, {discoveryCommitAt: baseAt});
  assert.equal(replayRecorded(input([sameSecond])).window.snapshots, 1);
  const nextSecond = reportPair(1, baseAt + 1000, {discoveryCommitAt: baseAt});
  assert.throws(() => replayRecorded(input([nextSecond])), /RECORDED_COMMIT_TIME_MISMATCH/);
});

test('recorded mode rejects unpinned depth and mismatched or nonchronological commits', () => {
  const unpinned = reportPair(1, baseAt, {
    signals: [event()],
    depthObservations: [{eventId: signalId, sourceTime: baseAt + 1_000,
      receivedAt: baseAt + 1_000}]
  });
  assert.throws(() => replayRecorded(input([unpinned])), /UNPINNED_DEPTH_OBSERVATION/);

  const first = reportPair(1, baseAt);
  const second = reportPair(2, baseAt + DAY - 1);
  assert.throws(() => replayRecorded(input([second, first])), /RECORDED_SNAPSHOTS_NOT_CHRONOLOGICAL/);

  const futureCommit = reportPair(1, baseAt, {
    paperGeneratedAt: baseAt + 10_000,
    paperCommitAt: baseAt + 2_000
  });
  assert.throws(() => replayRecorded(input([futureCommit])), /RECORDED_COMMIT_TIME_MISMATCH/);
});

test('recorded hold7 exits on later depth after its signal drops out of the scan', () => {
  const entry = reportPair(1, baseAt, {
    signals: [event()], depthObservations: [depthObservation()],
    depthPin: pin(sha('5'), baseAt + 2_000)
  });
  const exitAt = baseAt + 8 * DAY;
  const exit = reportPair(2, exitAt, {
    depthObservations: [depthObservation(exitAt + 1_500)],
    depthPin: pin(sha('6'), exitAt + 2_000)
  });
  const result = replayRecorded(input([entry, exit]));
  assert.equal(result.arms.hold7.closedCount, 1);
  assert.ok(result.arms.hold7.realizedNetProceeds > 0);
  assert.equal(result.arms.hold30.openPositions.length, 1);
  assert.equal(result.arms.hold90.openPositions.length, 1);
  assert.throws(() => replayRecorded(input([exit])), /INVALID_OR_FUTURE_DEPTH_OBSERVATION/);
});

test('synthetic accounting reaches genuine 7/30/90-day maturity, not actual returns', () => {
  const entry = reportPair(1, baseAt, {
    signals: [event()],
    depthObservations: [depthObservation()],
    depthPin: pin(sha('5'), baseAt + 2_000),
    counts: {detected: 1, awaitingQuote: 0, paperOpened: 1, pendingExit: 0}
  });
  for (const arm of Object.values(entry.paper.arms)) arm.open = 1;

  const rows = [entry];
  for (const [index, day] of [7, 30, 90].entries()) {
    const at = baseAt + 3_000 + day * DAY;
    const snapshot = reportPair(index + 2, at, {
      depthObservations: [depthObservation(at + 1_500)],
      depthPin: pin(String(index + 6).repeat(40), at + 2_000),
      counts: {detected: 1, awaitingQuote: 0, paperOpened: 1, pendingExit: 0}
    });
    for (const [policy, days] of Object.entries({hold7: 7, hold30: 30, hold90: 90})) {
      snapshot.paper.arms[policy].open = day < days ? 1 : 0;
      snapshot.paper.arms[policy].closed = day < days ? 0 : 1;
    }
    snapshot.paper.arms.trend.open = 1;
    rows.push(snapshot);
  }

  const result = replayRecorded(input(rows));
  assert.equal(result.source, 'recorded-paper-dashboard-data');
  assert.equal(result.window.durationMs >= 90 * DAY, true);
  assert.equal(result.historicalEvidence.status, 'recorded_window');
  for (const [policy, days] of Object.entries({hold7: 7, hold30: 30, hold90: 90})) {
    assert.equal(result.arms[policy].maturePairedCount, 1, `${policy} maturity at ${days} days`);
    assert.equal(result.arms[policy].closedCount, 1, `${policy} production-path exit`);
    assert.ok(result.arms[policy].realizedNetProceeds > 0);
    assert.ok(Number.isFinite(result.arms[policy].realizedNetReturn));
  }
  assert.equal(result.arms.trend.maturePairedCount, 1);
  assert.equal(result.arms.trend.closedCount, 0);
});

test('recorded replay processes a generated full 90-day five-minute window with bounded report details', () => {
  const slotCount = 90 * 24 * 12 + 1;
  const snapshots = Array.from({length: slotCount}, (_, index) =>
    reportPair(index + 1, baseAt + index * 300_000));
  let streamedCoverage = 0;
  const result = replayRecorded(input(snapshots), {
    onCoverage: () => { streamedCoverage += 1; }
  });

  assert.equal(result.window.snapshots, 25_921);
  assert.equal(result.window.durationMs, 90 * DAY);
  assert.equal(result.historicalEvidence.horizons[90].status, 'window_covers_horizon');
  assert.equal(streamedCoverage, slotCount);
  assert.equal(result.coverage.length, 0);
  assert.equal(result.coverageSummary.snapshots, slotCount);
  assert.equal(result.coverageSummary.missingFiveMinuteSlots, null);
  assert.equal(result.coverageDetailsOmitted, true);
  assert.equal(result.excludedEventSummary.count, 0);
  assert.ok(Buffer.byteLength(JSON.stringify(result)) < 100_000);
});

test('two later publications of the same scanner slot are counted only once', () => {
  const first = reportPair(1, baseAt);
  const retry = reportPair(2, baseAt + 60_000);
  first.discovery.publicationSlotMs = baseAt;
  retry.discovery.publicationSlotMs = baseAt;
  assert.throws(() => replayRecorded(input([first, retry])), /INVALID_RECORDED_PUBLICATION_SLOT/);
  const next = reportPair(3, baseAt + 300_000);
  next.discovery.publicationSlotMs = baseAt + 300_000;
  assert.equal(replayRecorded(input([first, next])).window.snapshots, 2);
});

test('holding CLI consumes the compressed Git depth blob alongside its paper commit', async t => {
  const root = await mkdtemp(path.join(tmpdir(), 'meridian-native-depth-'));
  t.after(() => rm(root, {force: true, recursive: true}));
  async function savePin(metadata, name, bytes, originalBytes = bytes) {
    await writeFile(path.join(root, name), bytes);
    return {...metadata, file: name,
      sha256: createHash('sha256').update(originalBytes).digest('hex'),
      blobSha: createHash('sha1').update(`blob ${originalBytes.length}\0`).update(originalBytes).digest('hex')};
  }
  async function saveReport(metadata, name, value) {
    const bytes = Buffer.from(JSON.stringify(value));
    return savePin(metadata, name, gzipSync(bytes), bytes);
  }
  const snapshots = [];
  let priorState = createForwardState();
  let firstDiscovery;
  const detected = event();
  const days = [0, 1, 2, 8];
  for (const [index, day] of days.entries()) {
    const at = baseAt + day * DAY;
    const row = reportPair(index + 1, at, {signals: index === 0 ? [detected] : []});
    row.discovery.publicationSlotMs = at;
    if (index === 0) {
      row.discovery.coverage.status = 'complete';
      firstDiscovery = structuredClone(row.discovery);
    }
    if (index === 1 || index === 2) row.discovery = structuredClone(firstDiscovery);
    const snapshot = {generation: row.discoveryPin.commitSha,
      observedAt: row.discovery.observedAt, readAt: at + 2000,
      status: index === 0 ? 'complete' : index === 1 || index === 2 ? 'stale' : 'partial',
      events: row.discovery.signals};
    const now = at + 3000;
    const quotes = index === 1 ? [{eventId: signalId, status: 'unavailable',
      receivedAt: now, reasonCode: 'public_data_unavailable'}] :
      index === 2 ? [] : [depthObservation(at + 1500)];
    const {state, report} = advanceForwardPaper({state: priorState, snapshot, now, quotes});
    const archive = encodeRecordedDepthArchive({snapshot, now, priorState, initialCheckpoint: index === 0,
      observations: quotes.map(quote => ({event: detected, quote}))});
    priorState = state;
    priorState.depthArchives.push(archive.name);
    snapshots.push({
      discoveryPin: await saveReport(row.discoveryPin, `discovery-${index}.json.gz`, row.discovery),
      paperPin: await saveReport(row.paperPin, `paper-${index}.json.gz`, report),
      depthPin: await savePin(row.paperPin, archive.name, archive.compressed)
    });
  }
  const manifest = path.join(root, 'manifest.json');
  await writeFile(manifest, JSON.stringify(input(snapshots)));
  const result = JSON.parse(execFileSync(process.execPath, [
    'research/run-emerging-spot-holding-replay.mjs', '--recorded', manifest
  ], {encoding: 'utf8'}));
  assert.equal(result.historicalEvidence.status, 'recorded_window');
  assert.equal(result.arms.hold7.pairedEntryCount, 1);
  assert.equal(result.arms.hold7.closedCount, 1);
  assert.equal(result.arms.hold30.openPositions.length, 1);
  assert.deepEqual(result.coverage.map(r => r.observedAt),
    [baseAt, baseAt, baseAt, baseAt + 8 * DAY]);
  assert.deepEqual(result.coverage.map(r => [r.usableDepthCount, r.unavailableDepthCount]),
    [[1, 0], [0, 1], [0, 0], [1, 0]]);
  const loaded = await loadRecordedInput(manifest);
  const prefix = Array.from({length: 2050}, (_, index) => {
    const at = baseAt - (2050 - index) * 300_000;
    const pair = reportPair(index + 5, at);
    pair.discovery.publicationSlotMs = at;
    return pair;
  });
  const combined = replayRecorded(input([...prefix, ...loaded.snapshots]));
  assert.equal(combined.coverageSummary.snapshots, 2054);
  assert.equal(combined.coverageSummary.slotsWithTimestamp, 2052);
  assert.equal(combined.coverageSummary.missingFiveMinuteSlots, 8 * DAY / 300_000 - 1);
  const originalBlob = loaded.snapshots[1].discoveryPin.blobSha;
  loaded.snapshots[1].discoveryPin.blobSha = sha('e');
  assert.throws(() => replayRecorded(loaded), /INVALID_RECORDED_PUBLICATION_SLOT/);
  loaded.snapshots[1].discoveryPin.blobSha = originalBlob;
  loaded.snapshots[1].nativeDepth.run.snapshotReadAt = baseAt + 1000;
  assert.throws(() => replayRecorded(loaded), /RECORDED_COMMIT_TIME_MISMATCH/);
  snapshots[0].depthPin.commitSha = sha('e');
  await writeFile(manifest, JSON.stringify(input(snapshots)));
  await assert.rejects(replayRecordedFile(manifest), /NATIVE_DEPTH_PAPER_PAIR_MISMATCH/);
});

test('large summaries count missing intervals between explicit scanner slots', () => {
  const snapshots = Array.from({length: 2050}, (_, index) => {
    const at = baseAt + (index + (index >= 10 ? 2 : 0)) * 300_000;
    const pair = reportPair(index + 1, at);
    pair.discovery.publicationSlotMs = at;
    return pair;
  });
  const result = replayRecorded(input(snapshots));
  assert.equal(result.coverageSummary.slotsWithTimestamp, 2050);
  assert.equal(result.coverageSummary.missingFiveMinuteSlots, 2);
});
