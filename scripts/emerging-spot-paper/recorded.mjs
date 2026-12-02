import {createHash} from "node:crypto";
import {lstat, readFile, realpath} from "node:fs/promises";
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
const MAX_SNAPSHOTS = 2048;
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

function summarizeArm(state, policy, asOf, entered) {
  const arm = state.arms[policy];
  const closed = arm.closed;
  const entryCost = closed.reduce((sum, item) => sum + item.cost, 0);
  const netPnl = closed.reduce((sum, item) => sum + item.netPnl, 0);
  const maturePairedCount = entered.filter(item =>
    asOf >= item.enteredAt + HORIZONS[policy] * DAY).length;
  const unpriced = position => position.exitDepth?.status !== "observed" ||
    !position.exitDepth.fullSize || !Number.isSafeInteger(position.exitDepth.sourceTime) ||
    position.exitDepth.sourceTime > asOf ||
    asOf - position.exitDepth.sourceTime > MAX_QUOTE_AGE_MS;
  return {
    pairedEntryCount: entered.length,
    maturePairedCount,
    closedCount: closed.length,
    realizedNetProceeds: closed.reduce((sum, item) => sum + item.netProceeds, 0),
    realizedNetReturn: entryCost ? netPnl / entryCost : null,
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

export function replayRecorded(input) {
  assert(isRecord(input) && input.schemaVersion === 1 &&
    input.branch === "paper-dashboard-data" && Array.isArray(input.snapshots) &&
    input.snapshots.length > 0 && input.snapshots.length <= MAX_SNAPSHOTS,
  "INVALID_RECORDED_INPUT");
  let state = createForwardState();
  const coverage = [];
  let previousAssets = null;
  let prior = null;
  let incompleteSignalHistory = false;
  let paperStateMismatch = false;
  let nativeSequence = false;
  for (const row of input.snapshots) {
    const times = validateSnapshotPair(row, prior, state.detections);
    const snapshotCoverage = rankedCoverage(row.discovery, previousAssets);
    previousAssets = new Set(row.discovery.assets.filter(asset => typeof asset.id === "string")
      .map(asset => asset.id));
    const nativeDepth = row.nativeDepth;
    incompleteSignalHistory ||= !nativeDepth && !snapshotCoverage.signalHistoryComplete;
    const paperCounts = row.paper.counts;
    coverage.push({
      discoveryCommitSha: row.discoveryPin.commitSha,
      discoveryBlobSha: row.discoveryPin.blobSha,
      paperCommitSha: row.paperPin.commitSha,
      paperBlobSha: row.paperPin.blobSha,
      observedAt: times.observedAt,
      paperGeneratedAt: times.paperGeneratedAt,
      ...snapshotCoverage,
      reportedForwardCounts: structuredClone(paperCounts),
      depthObservationCount: nativeDepth?.observations.length ?? row.depthObservations?.length ?? 0,
      ...(nativeDepth ? {
        usableDepthCount: nativeDepth.observations.filter(item => item.status === "usable").length,
        unavailableDepthCount: nativeDepth.observations.filter(item => item.status === "unavailable").length,
        rejectedDepthCount: nativeDepth.observations.filter(item => item.status === "unusable").length
      } : {}),
      depthEvidence: row.depthPin ? "commit_pinned" : "not_archived"
    });
    if (nativeDepth) {
      const run = nativeDepth.run;
      assert(row.depthPin?.commitSha === row.paperPin.commitSha &&
        run.snapshotGeneration === row.discoveryPin.commitSha &&
        milliseconds(run.snapshotObservedAt) === times.observedAt &&
        run.snapshotStatus === row.paper.source.status && run.now === times.paperGeneratedAt,
      "NATIVE_DEPTH_PAPER_PAIR_MISMATCH");
      assert(nativeSequence || nativeDepth.checkpoint, "MISSING_NATIVE_REPLAY_CHECKPOINT");
      const advanced = replayRecordedDepth(nativeDepth, nativeSequence ? state : undefined);
      state = advanced.state;
      nativeSequence = true;
      paperStateMismatch ||= !isDeepStrictEqual(advanced.report.arms, row.paper.arms) ||
        !isDeepStrictEqual(advanced.report.source, row.paper.source);
    } else if (nativeSequence) {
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
    const replayCountsMatch = paperCounts.detected === state.totalDetected &&
      paperCounts.awaitingQuote === Object.values(state.detections)
        .filter(record => record.status === "awaiting_quote").length &&
      paperCounts.paperOpened === state.paperOpenedCount &&
      paperCounts.pendingExit === POLICIES.reduce((sum, policy) =>
        sum + state.arms[policy].positions.filter(position => position.pendingExit).length, 0) &&
      POLICIES.every(policy => row.paper.arms[policy].open === state.arms[policy].positions.length &&
        row.paper.arms[policy].closed === state.arms[policy].closedCount);
    paperStateMismatch ||= !replayCountsMatch;
    prior = times;
  }
  const asOf = prior.paperGeneratedAt;
  const entered = Object.values(state.detections)
    .filter(record => record.status === "paper_opened")
    .map(record => ({eventId: record.eventId, enteredAt: record.entryAt}));
  const lastAt = coverage.at(-1).observedAt;
  const spanMs = lastAt - coverage[0].observedAt;
  const historicalStatus = incompleteSignalHistory || paperStateMismatch
    ? "insufficient_evidence" : "recorded_window";
  const historicalReason = incompleteSignalHistory ? "discovery_signal_history_truncated" :
    paperStateMismatch ? "paper_report_not_reproduced_from_recorded_events_and_depth" : null;
  const excludedEvents = Object.values(state.detections)
    .filter(record => record.status !== "paper_opened")
    .map(record => ({
      eventId: record.eventId,
      assetId: record.metadata.id,
      detectedAt: record.detectedAt,
      reason: record.pending?.reasonCode ?? "no_executable_depth_observed"
    }));
  return {
    schemaVersion: "MERIDIAN-EMERGING-SPOT-RECORDED-REPLAY-1",
    source: "recorded-paper-dashboard-data",
    branch: input.branch,
    window: {
      from: coverage[0].observedAt,
      to: lastAt,
      durationMs: spanMs,
      durationHours: spanMs / 3_600_000,
      snapshots: coverage.length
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
    coverage,
    depthEvidence: coverage.some(item => (item.usableDepthCount ?? item.depthObservationCount) > 0)
      ? "commit_pinned_depth_observations_present"
      : nativeSequence ? "archived_without_usable_depth" : "no_depth_archive_no_fills",
    costAssumptions: {
      ...structuredClone(input.snapshots.at(-1).paper.costPolicy),
      source: "existing_forward_paper_report"
    },
    arms: Object.fromEntries(POLICIES.map(policy =>
      [policy, summarizeArm(state, policy, asOf, entered)])),
    excludedEvents,
    asOf
  };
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

export async function loadRecordedInput(manifestPath) {
  const absolute = path.resolve(manifestPath);
  const manifest = JSON.parse(await readFile(absolute, "utf8"));
  const root = path.dirname(absolute);
  assert(isRecord(manifest) && manifest.schemaVersion === 1 &&
    manifest.branch === "paper-dashboard-data" && Array.isArray(manifest.snapshots) &&
    manifest.snapshots.length > 0 && manifest.snapshots.length <= MAX_SNAPSHOTS,
  "INVALID_RECORDED_MANIFEST");
  const snapshots = [];
  for (const entry of manifest.snapshots) {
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
    snapshots.push(row);
  }
  return {...manifest, snapshots};
}

export async function replayRecordedFile(manifestPath) {
  return replayRecorded(await loadRecordedInput(manifestPath));
}
