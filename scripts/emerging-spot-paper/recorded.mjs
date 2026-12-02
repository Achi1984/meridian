import {createHash} from "node:crypto";
import {lstat, readFile, realpath, stat} from "node:fs/promises";
import path from "node:path";
import {isDeepStrictEqual} from "node:util";
import {decodeRecordedDepthArchive, RECORDED_DEPTH_PREFIX, replayRecordedDepth} from "./recorded-replay.mjs";
import {gunzipSync} from "node:zlib";
import {advanceForwardPaper, createForwardState, MAX_QUOTE_AGE_MS} from "./forward.mjs";

const DAY = 86_400_000;
const POLICIES = ["hold7", "hold30", "hold90", "trend"];
const HORIZONS = {hold7: 7, hold30: 30, hold90: 90, trend: 7};
const SHA1 = /^[a-f0-9]{40}$/;
const SHA256 = /^[a-f0-9]{64}$/;
const MAX_PINNED_FILE_BYTES = 8_000_000;
const MAX_MANIFEST_BYTES = 64_000_000;
const MAX_REPORT_DETAILS = 2048;
const isRecord = value => value !== null && typeof value === "object" && !Array.isArray(value);
const assert = (condition, code) => {
  if (!condition) throw new Error(code);
};

function milliseconds(value) {
  const parsed = typeof value === "string" ? Date.parse(value) : value;
  return Number.isSafeInteger(parsed) && parsed >= 0 ? parsed : null;
}

function gitBlobSha(bytes) {
  return createHash("sha1").update(`blob ${bytes.length}\0`).update(bytes).digest("hex");
}

function validatePin(pin, key) {
  assert(isRecord(pin) && SHA1.test(pin.commitSha ?? "") &&
    typeof pin.committedAt === "string" && milliseconds(pin.committedAt) !== null &&
    SHA1.test(pin.blobSha ?? "") && SHA256.test(pin.sha256 ?? "") &&
    typeof pin.file === "string" && pin.file.endsWith(".json.gz"),
  `INVALID_${key.toUpperCase()}_PIN`);
}

function rankedCoverage(discovery, previousAssets) {
  const assets = discovery.assets;
  assert(Array.isArray(assets), "INVALID_DISCOVERY_ASSETS");
  const emerging = assets.filter(asset => Number.isInteger(asset.rank) &&
    asset.rank > 100 && asset.rank <= 1000);
  const counts = {};
  for (const asset of emerging) {
    const status = typeof asset.emerging === "string" ? asset.emerging : "unknown";
    counts[status] = (counts[status] ?? 0) + 1;
  }
  const assetIds = assets.filter(asset => typeof asset.id === "string").map(asset => asset.id);
  const currentAssets = new Set(assetIds);
  const droppedOut = previousAssets
    ? [...previousAssets].filter(id => !currentAssets.has(id)).sort()
    : [];
  return {
    observedAssets: assets.length,
    emergingBandAssets: emerging.length,
    emergingBandByStatus: counts,
    emergingBandInsufficientHistory: emerging.filter(asset =>
      asset.emerging === "insufficient_history").length,
    rankCoverageStatus: discovery.coverage?.rankCoverage?.status ??
      discovery.coverage?.status ?? "unknown",
    signalCount: discovery.signalCount,
    signalsIncluded: discovery.signals.length,
    signalHistoryComplete: discovery.signalCount === discovery.signals.length,
    droppedOutAssetCount: droppedOut.length,
    droppedOutAssets: droppedOut
  };
}

export function validateSnapshotPair(row, previous, priorDetections) {
  assert(isRecord(row) && isRecord(row.discovery) && isRecord(row.paper),
    "INVALID_RECORDED_SNAPSHOT");
  const {discovery, paper} = row;
  validatePin(row.discoveryPin, "discovery");
  validatePin(row.paperPin, "paper");
  const discoveryCommittedAt = milliseconds(row.discoveryPin.committedAt);
  const paperCommittedAt = milliseconds(row.paperPin.committedAt);
  const observedAt = milliseconds(discovery.observedAt);
  const paperGeneratedAt = milliseconds(paper.generatedAt);
  const sourceObservedAt = milliseconds(paper.source?.observedAt);
  const discoveryCoverageStatus = discovery.coverage?.status ?? "partial";
  const native = row.nativeDepth;
  assert(discovery.schemaVersion === 1 && Array.isArray(discovery.assets) &&
    Array.isArray(discovery.signals) && Number.isSafeInteger(discovery.signalCount) &&
    discovery.signalCount >= discovery.signals.length,
  "INVALID_DISCOVERY_REPORT");
  assert(paper.schema === "EMERGING_SPOT_PAPER_FORWARD_V2" &&
    isRecord(paper.source) && isRecord(paper.counts) &&
    isRecord(paper.arms) && isRecord(paper.costPolicy) &&
    paper.lastSnapshotGeneration === paper.source.generation,
  "INVALID_PAPER_REPORT");
  let validStatus = paper.source.status === discoveryCoverageStatus;
  if (native) {
    const run = native.run;
    assert(row.depthPin?.commitSha === row.paperPin.commitSha &&
      run?.snapshotGeneration === row.discoveryPin.commitSha &&
      milliseconds(run.snapshotObservedAt) === observedAt &&
      run.now === paperGeneratedAt && run.snapshotStatus === paper.source.status,
    "NATIVE_DEPTH_PAPER_PAIR_MISMATCH");
    const readAt = milliseconds(run?.snapshotReadAt);
    const age = readAt === null || observedAt === null ? null : readAt - observedAt;
    const expectedStatus = age === null ? null :
      discoveryCoverageStatus === "complete" && age >= 0 && age <= 30 * 60_000
        ? "complete" : age < 0 || age > 30 * 60_000 ? "stale" : "partial";
    validStatus = readAt !== null && readAt <= paperGeneratedAt &&
      paper.source.status === expectedStatus;
  }
  assert(row.discoveryPin.commitSha === paper.source.generation &&
    sourceObservedAt === observedAt && observedAt !== null &&
    paperGeneratedAt !== null && paperGeneratedAt >= observedAt &&
    paperGeneratedAt <= paperCommittedAt + 999 && observedAt <= discoveryCommittedAt + 999 &&
    discoveryCommittedAt <= paperCommittedAt &&
    ["complete", "partial", "stale", "unavailable"].includes(discoveryCoverageStatus) &&
    validStatus,
  "RECORDED_COMMIT_TIME_MISMATCH");
  assert(POLICIES.every(policy => isRecord(paper.arms[policy]) &&
    paper.arms[policy].currency === paper.settlementCurrency),
  "INVALID_RECORDED_PAPER_ARMS");
  const slot = discovery.publicationSlotMs;
  const repeatedNativeDiscovery = Boolean(native && previous &&
    row.discoveryPin.blobSha === previous.discoveryBlobSha &&
    observedAt === previous.observedAt);
  if (slot !== undefined) {
    assert(Number.isSafeInteger(slot) && slot >= 0 && slot % 300_000 === 0 &&
      slot <= observedAt && (slot > (previous?.lastPublicationSlot ?? -1) ||
        repeatedNativeDiscovery && slot === previous?.lastPublicationSlot),
    "INVALID_RECORDED_PUBLICATION_SLOT");
  }
  if (previous) {
    assert((observedAt > previous.observedAt || repeatedNativeDiscovery) &&
      paperGeneratedAt > previous.paperGeneratedAt &&
      discoveryCommittedAt >= previous.discoveryCommittedAt &&
      paperCommittedAt >= previous.paperCommittedAt,
      "RECORDED_SNAPSHOTS_NOT_CHRONOLOGICAL");
  }
  for (const asset of discovery.assets) {
    for (const field of ["observedAt", "rankObservedAt"]) {
      if (asset[field] !== undefined && asset[field] !== null) {
        const time = milliseconds(asset[field]);
        assert(time !== null && time <= observedAt, "FUTURE_DISCOVERY_ASSET");
      }
    }
  }
  for (const event of discovery.signals) {
    const timeFields = ["detectedAt", "firstObservedAt", "assetFirstObservedAt", "rankObservedAt"]
      .filter(field => event?.[field] !== undefined && event[field] !== null)
      .map(field => milliseconds(event[field]));
    assert(timeFields.length > 0 && timeFields.every(time => time !== null && time <= observedAt),
      "FUTURE_DISCOVERY_EVENT");
  }
  const depthObservations = row.depthObservations ?? [];
  assert(Array.isArray(depthObservations), "INVALID_DEPTH_OBSERVATIONS");
  const signalTimes = new Map(discovery.signals.map(event =>
    [event.eventId, milliseconds(event.detectedAt)]));
  for (const quote of depthObservations) {
    const detectedAt = priorDetections[quote?.eventId]?.detectedAt ?? signalTimes.get(quote?.eventId);
    assert(isRecord(quote) && Number.isSafeInteger(detectedAt) &&
      Number.isSafeInteger(quote.sourceTime) && Number.isSafeInteger(quote.receivedAt) &&
      quote.sourceTime >= detectedAt &&
      quote.sourceTime <= quote.receivedAt && quote.receivedAt <= paperGeneratedAt,
    "INVALID_OR_FUTURE_DEPTH_OBSERVATION");
  }
  if (row.depthPin) {
    validatePin(row.depthPin, "depth");
    assert(milliseconds(row.depthPin.committedAt) <= paperCommittedAt + 999,
      "FUTURE_DEPTH_COMMIT");
  } else {
    assert(depthObservations.length === 0, "UNPINNED_DEPTH_OBSERVATION");
  }
  return {observedAt, paperGeneratedAt, discoveryCommittedAt, paperCommittedAt,
    lastPublicationSlot: slot ?? previous?.lastPublicationSlot,
    discoveryBlobSha: row.discoveryPin.blobSha};
}

function summarizeArm(state, policy, asOf, enteredCount, maturePairedCount, totals) {
  const arm = state.arms[policy];
  const unpriced = position => position.exitDepth?.status !== "observed" ||
    !position.exitDepth.fullSize || !Number.isSafeInteger(position.exitDepth.sourceTime) ||
    position.exitDepth.sourceTime > asOf ||
    asOf - position.exitDepth.sourceTime > MAX_QUOTE_AGE_MS;
  return {
    pairedEntryCount: enteredCount,
    maturePairedCount,
    closedCount: arm.closedCount,
    realizedNetProceeds: totals[policy].netProceeds,
    realizedNetReturn: totals[policy].entryCost
      ? totals[policy].netPnl / totals[policy].entryCost : null,
    openPositions: arm.positions.map(position => ({
      eventId: position.eventId,
      assetId: position.assetId,
      enteredAt: position.enteredAt,
      valuation: unpriced(position) ? "unavailable" : "full_size_bid",
      pendingExit: position.pendingExit,
      exitDepth: position.exitDepth
    })),
    unpricedCases: arm.positions.filter(unpriced)
      .map(position => ({
        eventId: position.eventId,
        assetId: position.assetId,
        reason: position.exitDepth?.reason ??
          (position.exitDepth?.sourceTime === undefined ? "no_full_size_depth" : "stale_quote")
      })),
    pendingExits: arm.positions.filter(position => position.pendingExit)
      .map(position => ({eventId: position.eventId, ...position.pendingExit}))
  };
}

function createReplay(snapshotCount, options = {}) {
  const keepDetails = snapshotCount <= MAX_REPORT_DETAILS;
  return {
    snapshotCount,
    keepDetails,
    onCoverage: options.onCoverage,
    onExcludedEvent: options.onExcludedEvent,
    state: createForwardState(),
    coverage: keepDetails ? [] : null,
    coverageSummary: {
      snapshots: 0,
      slotsWithTimestamp: 0,
      missingFiveMinuteSlots: 0,
      signals: 0,
      depthObservations: 0,
      emergingBandAssets: 0,
      emergingBandInsufficientHistory: 0,
      droppedOutAssets: 0,
      rankCoverageByStatus: {}
    },
    totals: Object.fromEntries(POLICIES.map(policy => [policy, {
      entryCost: 0, netPnl: 0, netProceeds: 0
    }])),
    previousAssets: null,
    prior: null,
    firstObservedAt: null,
    lastObservedAt: null,
    lastCostPolicy: null,
    incompleteSignalHistory: false,
    nativeSequence: false,
    hasDepthEvidence: false,
    paperStateMismatch: false
  };
}

function replaySnapshot(replay, row) {
  let state = replay.state;
  const times = validateSnapshotPair(row, replay.prior, state.detections);
  const snapshotCoverage = rankedCoverage(row.discovery, replay.previousAssets);
  replay.previousAssets = new Set(row.discovery.assets.filter(asset => typeof asset.id === "string")
    .map(asset => asset.id));
  const nativeDepth = row.nativeDepth;
  replay.incompleteSignalHistory ||= !nativeDepth && !snapshotCoverage.signalHistoryComplete;
  const paperCounts = row.paper.counts;
  const coverageRow = {
      discoveryCommitSha: row.discoveryPin.commitSha,
      discoveryBlobSha: row.discoveryPin.blobSha,
      paperCommitSha: row.paperPin.commitSha,
      paperBlobSha: row.paperPin.blobSha,
      observedAt: times.observedAt,
      paperGeneratedAt: times.paperGeneratedAt,
      ...snapshotCoverage,
      reportedForwardCounts: replay.keepDetails ? structuredClone(paperCounts) : paperCounts,
      depthObservationCount: nativeDepth?.observations.length ?? row.depthObservations?.length ?? 0,
      ...(nativeDepth ? {
        usableDepthCount: nativeDepth.observations.filter(item => item.status === "usable").length,
        unavailableDepthCount: nativeDepth.observations.filter(item => item.status === "unavailable").length,
        rejectedDepthCount: nativeDepth.observations.filter(item => item.status === "unusable").length
      } : {}),
      depthEvidence: row.depthPin ? "commit_pinned" : "not_archived"
  };
  replay.hasDepthEvidence ||= (coverageRow.usableDepthCount ?? coverageRow.depthObservationCount) > 0;
  if (nativeDepth) {
    for (const key of ["usableDepthCount", "unavailableDepthCount", "rejectedDepthCount"]) {
      replay.coverageSummary[key] = (replay.coverageSummary[key] ?? 0) + coverageRow[key];
    }
  }
  const slot = row.discovery.publicationSlotMs;
  if (slot === undefined) {
    replay.coverageSummary.missingFiveMinuteSlots = null;
  } else if (slot !== replay.prior?.lastPublicationSlot) {
    replay.coverageSummary.slotsWithTimestamp += 1;
    if (replay.coverageSummary.missingFiveMinuteSlots !== null &&
        replay.prior?.lastPublicationSlot !== undefined) {
      replay.coverageSummary.missingFiveMinuteSlots += (slot - replay.prior.lastPublicationSlot) / 300_000 - 1;
    }
  }
  replay.coverageSummary.snapshots += 1;
  replay.coverageSummary.signals += snapshotCoverage.signalCount;
  replay.coverageSummary.depthObservations += coverageRow.depthObservationCount;
  replay.coverageSummary.emergingBandAssets += snapshotCoverage.emergingBandAssets;
  replay.coverageSummary.emergingBandInsufficientHistory +=
    snapshotCoverage.emergingBandInsufficientHistory;
  replay.coverageSummary.droppedOutAssets += snapshotCoverage.droppedOutAssetCount;
  const rankStatus = ["complete", "partial", "stale", "unavailable", "unknown"]
    .includes(snapshotCoverage.rankCoverageStatus)
    ? snapshotCoverage.rankCoverageStatus : "other";
  replay.coverageSummary.rankCoverageByStatus[rankStatus] =
    (replay.coverageSummary.rankCoverageByStatus[rankStatus] ?? 0) + 1;
  if (replay.keepDetails) replay.coverage.push(coverageRow);
  replay.onCoverage?.(coverageRow);
  replay.firstObservedAt ??= times.observedAt;
  replay.lastObservedAt = times.observedAt;
  replay.lastCostPolicy = row.paper.costPolicy;

  if (nativeDepth) {
    const run = nativeDepth.run;
    assert(row.depthPin?.commitSha === row.paperPin.commitSha &&
      run.snapshotGeneration === row.discoveryPin.commitSha &&
      milliseconds(run.snapshotObservedAt) === times.observedAt &&
      run.snapshotStatus === row.paper.source.status && run.now === times.paperGeneratedAt,
    "NATIVE_DEPTH_PAPER_PAIR_MISMATCH");
    assert(replay.nativeSequence || nativeDepth.checkpoint, "MISSING_NATIVE_REPLAY_CHECKPOINT");
    const advanced = replayRecordedDepth(nativeDepth, replay.nativeSequence ? state : undefined);
    state = advanced.state;
    replay.nativeSequence = true;
    replay.paperStateMismatch ||= !isDeepStrictEqual(advanced.report.arms, row.paper.arms) ||
      !isDeepStrictEqual(advanced.report.source, row.paper.source);
  } else if (replay.nativeSequence) {
    throw new Error("MISSING_NATIVE_DEPTH_RUN");
  } else if (snapshotCoverage.signalHistoryComplete) {
    const advanced = advanceForwardPaper({
      state,
      snapshot: {
        generation: row.discoveryPin.commitSha,
        status: row.discovery.coverage?.status ?? "partial",
        observedAt: row.discovery.observedAt,
        readAt: times.paperGeneratedAt,
        events: row.discovery.signals
      },
      quotes: row.depthObservations ?? [],
      now: times.paperGeneratedAt
    });
    state = advanced.state;
  }
  replay.state = state;

  const replayCountsMatch = paperCounts.detected === state.totalDetected &&
    paperCounts.awaitingQuote === Object.values(state.detections)
      .filter(record => record.status === "awaiting_quote").length &&
    paperCounts.paperOpened === state.paperOpenedCount &&
    paperCounts.pendingExit === POLICIES.reduce((sum, policy) =>
      sum + state.arms[policy].positions.filter(position => position.pendingExit).length, 0) &&
    POLICIES.every(policy => row.paper.arms[policy].open === state.arms[policy].positions.length &&
      row.paper.arms[policy].closed === state.arms[policy].closedCount);
  replay.paperStateMismatch ||= !replayCountsMatch;
  for (const policy of POLICIES) {
    const closed = state.arms[policy].closed;
    for (const item of closed) {
      replay.totals[policy].entryCost += item.netProceeds - item.netPnl;
      replay.totals[policy].netPnl += item.netPnl;
      replay.totals[policy].netProceeds += item.netProceeds;
    }
    state.arms[policy].closed = [];
  }
  state.journal = [];
  replay.prior = times;
}

function finishReplay(replay) {
  const {state} = replay;
  const asOf = replay.prior.paperGeneratedAt;
  const lastAt = replay.lastObservedAt;
  const spanMs = lastAt - replay.firstObservedAt;
  const enteredCount = {total: 0, mature: Object.fromEntries(POLICIES.map(policy => [policy, 0]))};
  const excludedEvents = replay.keepDetails ? [] : null;
  const excludedSummary = {count: 0, byReason: {}};
  for (const record of Object.values(state.detections)) {
    if (record.status === "paper_opened") {
      enteredCount.total += 1;
      for (const policy of POLICIES) {
        if (asOf >= record.entryAt + HORIZONS[policy] * DAY) {
          enteredCount.mature[policy] += 1;
        }
      }
    } else {
      const event = {
        eventId: record.eventId,
        assetId: record.metadata.id,
        detectedAt: record.detectedAt,
        reason: record.pending?.reasonCode ?? "no_executable_depth_observed"
      };
      excludedSummary.count += 1;
      excludedSummary.byReason[event.reason] = (excludedSummary.byReason[event.reason] ?? 0) + 1;
      if (replay.keepDetails) excludedEvents.push(event);
      replay.onExcludedEvent?.(event);
    }
  }
  const historicalStatus = replay.incompleteSignalHistory || replay.paperStateMismatch
    ? "insufficient_evidence" : "recorded_window";
  const historicalReason = replay.incompleteSignalHistory ? "discovery_signal_history_truncated" :
    replay.paperStateMismatch ? "paper_report_not_reproduced_from_recorded_events_and_depth" : null;
  const result = {
    schemaVersion: "MERIDIAN-EMERGING-SPOT-RECORDED-REPLAY-1",
    source: "recorded-paper-dashboard-data",
    branch: "paper-dashboard-data",
    window: {
      from: replay.firstObservedAt,
      to: lastAt,
      durationMs: spanMs,
      durationHours: spanMs / 3_600_000,
      snapshots: replay.snapshotCount
    },
    historicalEvidence: {
      status: historicalStatus,
      reason: historicalReason,
      horizons: Object.fromEntries([7, 30, 90].map(days => [days, {
        status: spanMs >= days * DAY && historicalStatus === "recorded_window"
          ? "window_covers_horizon" : "insufficient_evidence",
        reason: spanMs >= days * DAY && historicalStatus === "recorded_window"
          ? null : historicalReason ?? "recorded_window_shorter_than_horizon"
      }]))
    },
    coverage: replay.coverage ?? [],
    depthEvidence: replay.hasDepthEvidence ? "commit_pinned_depth_observations_present"
      : replay.nativeSequence ? "archived_without_usable_depth" : "no_depth_archive_no_fills",
    costAssumptions: {
      ...structuredClone(replay.lastCostPolicy),
      source: "existing_forward_paper_report"
    },
    arms: Object.fromEntries(POLICIES.map(policy =>
      [policy, summarizeArm(state, policy, asOf, enteredCount.total,
        enteredCount.mature[policy], replay.totals)])),
    excludedEvents: excludedEvents ?? [],
    asOf
  };
  if (!replay.keepDetails) {
    result.coverageSummary = replay.coverageSummary;
    result.excludedEventSummary = excludedSummary;
    result.coverageDetailsOmitted = true;
    result.excludedEventDetailsOmitted = true;
    result.detailsAvailableVia = "--details-jsonl";
  }
  return result;
}

export function replayRecorded(input, options = {}) {
  assert(isRecord(input) && input.schemaVersion === 1 &&
    input.branch === "paper-dashboard-data" && Array.isArray(input.snapshots) &&
    input.snapshots.length > 0,
  "INVALID_RECORDED_INPUT");
  const replay = createReplay(input.snapshots.length, options);
  for (const row of input.snapshots) replaySnapshot(replay, row);
  return finishReplay(replay);
}

async function loadPinnedFile(root, pin, label) {
  validatePin(pin, label);
  const absolute = path.resolve(root, pin.file);
  const rootPath = path.resolve(root) + path.sep;
  assert(absolute.startsWith(rootPath), "RECORDED_PATH_OUTSIDE_INPUT");
  const [realRoot, realFile, fileInfo] = await Promise.all([
    realpath(root), realpath(absolute), lstat(absolute)
  ]);
  assert(fileInfo.isFile() && realFile.startsWith(realRoot + path.sep),
    "RECORDED_PATH_OUTSIDE_INPUT");
  assert(fileInfo.size <= MAX_PINNED_FILE_BYTES, "RECORDED_FILE_TOO_LARGE");
  const compressed = await readFile(absolute);
  const nativeDepth = label === "depth" && path.basename(pin.file).startsWith(RECORDED_DEPTH_PREFIX);
  // Discovery/report pins identify JSON Git blobs; the host stores native depth as a gzip Git blob.
  const bytes = nativeDepth ? compressed : gunzipSync(compressed, {maxOutputLength: 8_000_000});
  assert(gitBlobSha(bytes) === pin.blobSha &&
    createHash("sha256").update(bytes).digest("hex") === pin.sha256,
  `RECORDED_${label.toUpperCase()}_HASH_MISMATCH`);
  if (nativeDepth) return decodeRecordedDepthArchive(bytes, path.basename(pin.file));
  return JSON.parse(bytes.toString("utf8"));
}

async function readRecordedManifest(manifestPath) {
  const absolute = path.resolve(manifestPath);
  const fileInfo = await stat(absolute);
  assert(fileInfo.isFile() && fileInfo.size <= MAX_MANIFEST_BYTES,
    "RECORDED_MANIFEST_TOO_LARGE");
  const manifestBytes = await readFile(absolute);
  assert(manifestBytes.length <= MAX_MANIFEST_BYTES, "RECORDED_MANIFEST_TOO_LARGE");
  const manifest = JSON.parse(manifestBytes.toString("utf8"));
  const root = path.dirname(absolute);
  assert(isRecord(manifest) && manifest.schemaVersion === 1 &&
    manifest.branch === "paper-dashboard-data" && Array.isArray(manifest.snapshots) &&
    manifest.snapshots.length > 0,
  "INVALID_RECORDED_MANIFEST");
  return {absolute, root, manifest};
}

async function loadRecordedRow(root, entry) {
  const discovery = await loadPinnedFile(root, entry.discoveryPin, "discovery");
  const paper = await loadPinnedFile(root, entry.paperPin, "paper");
  const row = {...entry, discovery, paper};
  if (entry.depthPin) {
    const depth = await loadPinnedFile(root, entry.depthPin, "depth");
    if (path.basename(entry.depthPin.file).startsWith(RECORDED_DEPTH_PREFIX)) {
      row.nativeDepth = depth;
    } else {
      assert(isRecord(depth) && depth.schemaVersion === 1 &&
        Array.isArray(depth.observations), "INVALID_DEPTH_ARCHIVE");
      row.depthObservations = depth.observations;
    }
  }
  return row;
}

export async function loadRecordedInput(manifestPath) {
  const {root, manifest} = await readRecordedManifest(manifestPath);
  const snapshots = [];
  for (const entry of manifest.snapshots) snapshots.push(await loadRecordedRow(root, entry));
  return {...manifest, snapshots};
}

export async function replayRecordedFile(manifestPath, options = {}) {
  const {root, manifest} = await readRecordedManifest(manifestPath);
  const replay = createReplay(manifest.snapshots.length, options);
  for (const entry of manifest.snapshots) replaySnapshot(replay, await loadRecordedRow(root, entry));
  return finishReplay(replay);
}
