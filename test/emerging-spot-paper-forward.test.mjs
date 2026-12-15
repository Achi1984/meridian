import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {mkdtemp, rm, writeFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {gunzipSync, gzipSync} from "node:zlib";
import {advanceForwardPaper, createForwardState, prepareForwardState, SETTLEMENT_CURRENCY} from
  "../scripts/emerging-spot-paper/forward.mjs";
import {decodeRecordedDepthArchive, replayRecordedDepth} from
  "../scripts/emerging-spot-paper/recorded-replay.mjs";
import {replayRecordedArchives} from "../scripts/emerging-spot-paper/replay-recorded.mjs";
import {readDiscoverySnapshot, runHost} from "../scripts/emerging-spot-paper/host.mjs";

const DAY = 86_400_000;
const eventId = suffix => `discovery-${suffix.padStart(64, "0")}`;
const at = value => new Date(value).toISOString();
const market = observedAt => ({
  provider: "coingecko", canonicalAssetId: "new-asset",
  venue: "okx-eea", instrument: "NEW-USDC", base: "NEW", quoteCurrency: "USDC",
  identitySource: "coingecko-okx-ticker", observedAt,
  regionalAvailability: "public_eea_instrument_live", accountEligibility: "unverified"
});
const detection = (id = eventId("1"), options = {}) => ({
  version: 1, eventId: id, id: "new-asset", type: "new", rank: 350, band: "top500",
  detectedAt: at(1_000), firstObservedAt: at(1_000), assetFirstObservedAt: at(1_000),
  rankObservedAt: at(1_000), reason: "New to complete ranked universe",
  detectionCriteria: {entry: "new"},
  assetIdentity: {provider: "coingecko", id: "new-asset"},
  ...options
});
const snapshot = (generation, observedAt, events, readAt = observedAt + 1) => ({
  generation: generation.padStart(40, "0"), observedAt: at(observedAt),
  readAt, status: "complete", events
});
const quote = (id, sourceTime, options = {}) => ({
  eventId: id, canonicalAssetId: "new-asset", venue: "okx-eea",
  identitySource: "coingecko-okx-ticker", market: "NEW-USDC", base: "NEW",
  quoteCurrency: SETTLEMENT_CURRENCY, status: "active",
  marketMapping: market(sourceTime - 100),
  sourceTime, receivedAt: sourceTime + 100, tickSize: 0.01,
  stepSize: 0.01, minimumQuantity: 0.01,
  feeTreatment: {policy: "EMERGING_SPOT_MODELED_TAKER_FEE_V1",
    version: 1, feeBpsPerSide: 20, status: "modeled_unverified", currency: "USDC"},
  bids: [[9.9, 100]], asks: [[10, 100]], ...options
});
const applyQuote = (state, event, time, options = {}) => advanceForwardPaper({
  state, snapshot: snapshot("2", time, [event], time + 200),
  quotes: [quote(event.eventId, time, options)], now: time + 200
});

function legacyUsdtState(event, time) {
  const state = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("a", time, [event]), now: time + 1
  }).state;
  state.schema = "EMERGING_SPOT_PAPER_FORWARD_V1";
  state.settlementCurrency = "USDT";
  delete state.cashCurrency;
  state.generation = "a".repeat(40);
  for (const account of Object.values(state.arms)) delete account.untradeableBaseDust;
  const record = state.detections[event.eventId];
  record.market = {exchange: "binance", symbol: "NEWUSDT"};
  record.marketStatus = "verified";
  record.pending.reasonCode = "canonical_market_unverified";
  return state;
}

function hostFetchFixture(event, time, paperState = null, events = [event]) {
  const generation = "a".repeat(40);
  const treeId = "b".repeat(40);
  const reportBytes = Buffer.from(JSON.stringify({
    schemaVersion: 1, observedAt: at(time), coverage: {status: "complete"},
    signalCount: events.length, signals: events
  }));
  const stateBytes = Buffer.from(JSON.stringify({
    schemaVersion: 1, updatedAt: at(time), baselineAt: at(time),
    assets: {}, signals: events
  }));
  const blobId = bytes => createHash("sha1")
    .update(`blob ${bytes.length}\0`).update(bytes).digest("hex");
  const files = new Map([[blobId(reportBytes), reportBytes], [blobId(stateBytes), stateBytes]]);
  const treeEntries = [
    {path: "spot-discovery.json", type: "blob", mode: "100644", sha: blobId(reportBytes)},
    {path: "spot-discovery-state.json", type: "blob", mode: "100644", sha: blobId(stateBytes)}
  ];
  if (paperState) {
    const bytes = Buffer.from(JSON.stringify(paperState));
    const sha = blobId(bytes);
    files.set(sha, bytes);
    treeEntries.push({path: "emerging-spot-paper-state.json",
      type: "blob", mode: "100644", sha});
  }
  let head = generation;
  let commitNumber = 0;
  const commits = new Map([[generation, {tree: {sha: treeId}}]]);
  const trees = new Map([[treeId, {truncated: false, tree: treeEntries}]]);
  let published;
  let publishedRequestBytes = 0;
  let publishedDeletions = [];
  const fetchImpl = async (url, options = {}) => {
    const parsed = new URL(url);
    if (parsed.pathname.endsWith("/graphql")) {
      publishedRequestBytes = Buffer.byteLength(options.body);
      const request = JSON.parse(options.body);
      const additions = request.variables.input.fileChanges.additions;
      publishedDeletions = request.variables.input.fileChanges.deletions.map(row => row.path);
      published = additions.map(addition => {
        const bytes = Buffer.from(addition.contents, "base64");
        return {path: addition.path, bytes, body: JSON.parse(
          (addition.path.includes("-ledger-") || addition.path.includes("-depth-")
            ? gunzipSync(bytes) : bytes).toString("utf8"))};
      });
      const currentTree = trees.get(commits.get(head).tree.sha).tree;
      const nextTree = [...currentTree];
      for (const addition of additions) {
        const bytes = Buffer.from(addition.contents, "base64");
        const sha = blobId(bytes);
        files.set(sha, bytes);
        const existing = nextTree.findIndex(item => item.path === addition.path);
        const entry = {path: addition.path, type: "blob", mode: "100644", sha,
          size: bytes.length};
        if (existing < 0) nextTree.push(entry);
        else nextTree[existing] = entry;
      }
      for (const path of publishedDeletions) {
        const index = nextTree.findIndex(item => item.path === path);
        if (index >= 0) nextTree.splice(index, 1);
      }
      const nextTreeId = String(++commitNumber).padStart(40, "0");
      const nextHead = String(commitNumber + 100).padStart(40, "0");
      trees.set(nextTreeId, {truncated: false, tree: nextTree});
      commits.set(nextHead, {tree: {sha: nextTreeId}});
      head = nextHead;
      return {ok: true, json: async () => ({
        data: {createCommitOnBranch: {commit: {oid: nextHead}}}
      })};
    }
    const path = parsed.pathname.replace(/^\/repos\/owner\/repo\//, "");
    if (path === "git/ref/heads/paper-dashboard-data") {
      return {ok: true, json: async () => ({object: {sha: head}})};
    }
    if (path.startsWith("git/commits/") && commits.has(path.split("/").at(-1))) {
      return {ok: true, json: async () => commits.get(path.split("/").at(-1))};
    }
    if (path.startsWith("git/trees/") && trees.has(path.split("/").at(-1))) {
      return {ok: true, json: async () => trees.get(path.split("/").at(-1))};
    }
    const blob = files.get(path.split("/").at(-1));
    if (!blob) return {ok: false, status: 404};
    return {ok: true, json: async () => ({
      sha: path.split("/").at(-1), encoding: "base64", size: blob.length,
      content: blob.toString("base64")
    })};
  };
  return {fetchImpl, published: () => published,
    publishedRequestBytes: () => publishedRequestBytes,
    publishedDeletions: () => publishedDeletions,
    currentTree: () => trees.get(commits.get(head).tree.sha).tree,
    depthArchives: () => {
      const state = published?.find(row => row.path === "emerging-spot-paper-state.json")?.body;
      return (state?.depthArchives ?? []).map(path => {
        const entry = trees.get(commits.get(head).tree.sha).tree.find(row => row.path === path);
        return {path, bytes: files.get(entry?.sha)};
      });
    },
    head: () => head};
}

test("detection is durable and pending until a later source-timestamped full-size quote", () => {
  const found = detection(eventId("1"), {market: null, marketStatus: "unknown"});
  const first = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]), now: 1_200
  });
  assert.deepEqual(first.report.counts, {detected: 1, awaitingQuote: 1, paperOpened: 0, pendingExit: 0});
  assert.equal(first.state.detections[found.eventId].pending.reasonCode, "no_verified_okx_usdc_market");
  assert.equal(first.report.arms.hold7.cash, 1_000);

  const mapped = detection(found.eventId);
  const opened = applyQuote(first.state, mapped, 2_100, {
    marketMapping: market(2_150)
  });
  assert.deepEqual(opened.report.counts, {detected: 1, awaitingQuote: 0, paperOpened: 1, pendingExit: 0});
  assert.equal(opened.report.settlementCurrency, "USDC");
  assert.equal(opened.report.quoteFeed.status, "available");
  const fill = opened.state.journal.find(row => row.type === "paired_paper_entry");
  assert.equal(fill.detectedAt, 1_000);
  assert.equal(fill.enteredAt, 2_300);
  assert.equal(fill.quoteAt, 2_100);
  assert.equal(fill.observationAgeMs, 1_200);
  assert.equal(fill.timeToEntryMs, 1_300);
  assert.equal(fill.observationDelayMs, 100);
  assert.equal(fill.cohort, "unknown_listing_age");
  assert.equal(fill.costPolicy, "EMERGING_SPOT_MODELED_TAKER_FEE_V1");
  const lotUnits = opened.state.arms.hold7.positions[0].quantity / 0.01;
  assert.ok(Math.abs(lotUnits - Math.round(lotUnits)) < 1e-8);
  assert.equal(opened.report.arms.hold7.holdings[0].valuationType, "full_size_bid");
  assert.notEqual(opened.report.arms.hold7.netEquity, null);
});

test("decision-time stale quotes cannot create backdated paper entries", () => {
  const found = detection();
  const result = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]),
    quotes: [quote(found.eventId, 2_000)], now: 200_001
  });
  assert.equal(result.report.counts.paperOpened, 0);
  assert.equal(result.state.arms.hold7.positions.length, 0);
  assert.equal(result.state.detections[found.eventId].pending.reasonCode, "stale_quote");
});

test("total book age includes both delivery and decision latency", () => {
  const found = detection();
  const result = advanceForwardPaper({
    snapshot: snapshot("1", 1_000, [found]), now: 22_000,
    quotes: [quote(found.eventId, 2_000, {receivedAt: 12_000})]
  });
  assert.equal(result.report.counts.paperOpened, 0);
  assert.equal(result.state.detections[found.eventId].pending.reasonCode, "stale_quote");
});

test("replay after restart, retries, and concurrent stale copies cannot create duplicate paired entries", () => {
  const found = detection();
  const initial = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]), now: 1_200
  });
  const eventQuote = quote(found.eventId, 2_000);
  const committed = advanceForwardPaper({
    state: initial.state, snapshot: snapshot("2", 2_000, [found]), quotes: [eventQuote], now: 2_200
  });
  const restored = JSON.parse(JSON.stringify(committed.state));
  const retry = advanceForwardPaper({
    state: restored, snapshot: snapshot("2", 2_000, [found]), quotes: [eventQuote], now: 2_200
  });
  assert.equal(retry.state.journal.filter(row => row.type === "paired_paper_entry").length, 1);
  assert.equal(retry.state.arms.trend.positions.length, 1);
  assert.throws(() => advanceForwardPaper({
    state: initial.state,
    snapshot: snapshot("3", 3_000, [detection(found.eventId, {rank: 351})]), now: 3_200
  }), /IMMUTABLE_DETECTION_CHANGED/);
});

test("ticker-only, missing route, stale data and partial snapshots remain pending", () => {
  const found = detection();
  const first = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]), now: 1_200
  });
  const tickerOnly = quote(found.eventId, 2_000, {bids: undefined, asks: undefined});
  const result = advanceForwardPaper({
    state: first.state, snapshot: snapshot("2", 2_000, [found]),
    quotes: [tickerOnly], now: 2_200
  });
  assert.equal(result.report.counts.paperOpened, 0);
  assert.equal(result.state.detections[found.eventId].pending.reasonCode, "missing_executable_depth");

  const stale = advanceForwardPaper({
    state: first.state, snapshot: snapshot("3", 30_000, [found]),
    quotes: [quote(found.eventId, 1_000, {receivedAt: 30_000})], now: 30_100
  });
  assert.equal(stale.state.detections[found.eventId].pending.reasonCode, "stale_quote");
  const partial = advanceForwardPaper({
    state: first.state, snapshot: {...snapshot("4", 40_000, [found]), status: "partial"}, now: 40_100
  });
  assert.equal(partial.report.source.status, "partial");
  assert.equal(partial.report.source.stale, true);
  assert.equal(partial.report.counts.detected, 1);
  const future = advanceForwardPaper({
    state: first.state,
    snapshot: {...snapshot("5", 60_000, []), status: "stale", readAt: 50_000},
    now: 50_000
  });
  assert.equal(future.report.source.stale, true);
});

test("missing discovery publishes explicit zero counts and stale/unavailable status", () => {
  const result = advanceForwardPaper({
    state: createForwardState(),
    snapshot: {generation: "5".repeat(40), readAt: 50_000,
      observedAt: null, status: "unavailable", reason: "missing_committed_discovery_snapshot"},
    now: 50_000
  });
  assert.deepEqual(result.report.counts, {detected: 0, awaitingQuote: 0, paperOpened: 0, pendingExit: 0});
  assert.equal(result.report.source.status, "unavailable");
  assert.equal(result.report.source.stale, true);
  assert.equal(result.report.lastObservation, null);
});

test("valid event history is preserved from a partial generation without treating coverage as complete", () => {
  const found = detection();
  const result = advanceForwardPaper({
    state: createForwardState(),
    snapshot: {...snapshot("6", 1_000, [found]), status: "partial"},
    now: 1_200
  });
  assert.equal(result.report.source.status, "partial");
  assert.deepEqual(result.report.counts, {detected: 1, awaitingQuote: 1, paperOpened: 0, pendingExit: 0});
  assert.equal(result.state.detections[found.eventId].status, "awaiting_quote");
});

test("matured exits become pending on monotonic evaluation time with a partial source", () => {
  const found = detection();
  const initial = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]),
    quotes: [quote(found.eventId, 2_000)], now: 2_200
  });
  const due = initial.state.arms.hold7.positions[0].enteredAt + 7 * DAY;
  const result = advanceForwardPaper({
    state: initial.state,
    snapshot: {...snapshot("2", due - 1, []), status: "partial"},
    now: due + 10_000
  });
  assert.equal(result.state.arms.hold7.positions.length, 1);
  assert.equal(result.state.arms.hold7.positions[0].pendingExit.firstObservedAt, due + 10_000);
  assert.equal(result.report.counts.pendingExit, 1);
});

test("a remapped market cannot settle a position opened on a different instrument", () => {
  const found = detection();
  const opened = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]),
    quotes: [quote(found.eventId, 2_000)], now: 2_200
  });
  const due = opened.state.arms.hold7.positions[0].enteredAt + 7 * DAY;
  const changedMarket = quote(found.eventId, due + 100, {
    market: "OTHER-USDC",
    base: "OTHER",
    marketMapping: {...market(due), instrument: "OTHER-USDC", base: "OTHER"}
  });
  const result = advanceForwardPaper({
    state: opened.state, snapshot: snapshot("2", due + 100, []), quotes: [changedMarket],
    now: due + 200
  });
  assert.equal(result.state.arms.hold7.positions.length, 1);
  assert.equal(result.state.arms.hold7.positions[0].pendingExit.reason,
    "market_identity_changed");
  assert.equal(result.state.arms.hold7.closed.length, 0);
});

test("different discovery events for one canonical asset cannot double-reserve the same depth", () => {
  const first = detection(eventId("1"));
  const second = detection(eventId("2"));
  const result = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [first, second]),
    quotes: [quote(first.eventId, 2_000), quote(second.eventId, 2_100)], now: 2_300
  });
  assert.equal(result.report.counts.paperOpened, 1);
  assert.equal(result.state.arms.hold7.positions.length, 1);
  assert.equal(result.state.detections[second.eventId].pending.reasonCode,
    "duplicate_asset_allocation");
});

test("an asset remains managed after rank dropout; each horizon waits for and closes on a later bid", () => {
  for (const days of [7, 30, 90]) {
    const found = detection();
    const initial = advanceForwardPaper({
      state: createForwardState(), snapshot: snapshot("1", 1_000, [found]),
      quotes: [quote(found.eventId, 2_000)], now: 2_200
    });
    const position = initial.state.arms[`hold${days}`].positions[0];
    const due = position.enteredAt + days * DAY;
    const dropout = advanceForwardPaper({
      state: initial.state, snapshot: snapshot("2", due, []), now: due + 200
    });
    assert.equal(dropout.state.arms[`hold${days}`].positions.length, 1);
    assert.equal(dropout.state.arms[`hold${days}`].positions[0].pendingExit.reason,
      "executable_depth_unavailable");
    assert.equal(dropout.report.arms[`hold${days}`].netEquity, null);
    const refreshed = detection(found.eventId);
    const retried = advanceForwardPaper({
      state: dropout.state, snapshot: snapshot("2", due, []), now: due + 200
    });
    assert.equal(retried.state.journal.filter(row =>
      row.type === "pending_exit" && row.policy === `hold${days}`).length, 1);
    const updated = advanceForwardPaper({
      state: retried.state, snapshot: snapshot("3", due + 1_000, []), now: due + 1_200
    });
    assert.equal(updated.state.arms[`hold${days}`].positions[0].pendingExit.lastObservedAt, due + 1_200);
    assert.equal(updated.state.journal.filter(row =>
      row.type === "pending_exit_update" && row.policy === `hold${days}`).length, 1);
    const closed = applyQuote(updated.state, refreshed, due + 2_000);
    assert.equal(closed.state.arms[`hold${days}`].positions.length, 0);
    assert.equal(closed.state.arms[`hold${days}`].closed[0].exitedAt, due + 2_200);
    assert.equal(closed.report.counts.pendingExit, 0);
    assert.equal(closed.state.journal.filter(row =>
      row.type === "pending_exit_resolved" && row.policy === `hold${days}`).length, 1);
  }
});

test("trend arm exits only after seven days at an observed actionable 20% drawdown bid", () => {
  const found = detection();
  const opened = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]),
    quotes: [quote(found.eventId, 2_000)], now: 2_200
  });
  const enteredAt = opened.state.arms.trend.positions[0].enteredAt;
  const beforeMaturityAt = enteredAt + 7 * DAY - 1;
  const noExit = applyQuote(opened.state, detection(found.eventId), beforeMaturityAt, {
    bids: [[7.9, 100]], asks: [[8, 100]]
  });
  assert.equal(noExit.state.arms.trend.positions.length, 1);
  const exitAt = enteredAt + 7 * DAY;
  const exit = applyQuote(noExit.state, detection(found.eventId), exitAt,
    {bids: [[7.9, 100]], asks: [[8, 100]]});
  assert.equal(exit.state.arms.trend.positions.length, 0);
  assert.equal(exit.state.arms.trend.closed[0].exitedAt, exitAt + 200);
  assert.equal(exit.state.arms.trend.closed.length, 1);
});

test("out-of-order source quotes cannot backdate or replace a later observation", () => {
  const found = detection();
  const opened = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]),
    quotes: [quote(found.eventId, 2_000)], now: 2_200
  });
  const stale = applyQuote(opened.state, detection(found.eventId), 2_100, {
    sourceTime: 1_900, receivedAt: 2_150, bids: [[1, 100]], asks: [[1.1, 100]]
  });
  assert.equal(stale.state.arms.hold7.positions[0].lastQuoteAt, 2_000);
  assert.equal(stale.report.lastObservation.sourceTime, 2_000);
  assert.equal(stale.state.arms.hold7.closed.length, 0);
});

test("older unavailable exit observations cannot replace a newer pending-exit reason", () => {
  const found = detection();
  const opened = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]),
    quotes: [quote(found.eventId, 2_000)], now: 2_200
  });
  const due = opened.state.arms.hold7.positions[0].enteredAt + 7 * DAY;
  const pending = advanceForwardPaper({
    state: opened.state, snapshot: snapshot("2", due + 100, []), now: due + 200
  });
  const staleQuote = quote(found.eventId, due + 50, {
    receivedAt: due + 150, status: "illiquid"
  });
  const outOfOrder = advanceForwardPaper({
    state: pending.state,
    snapshot: snapshot("3", due + 200, [detection(found.eventId)]),
    quotes: [staleQuote], now: due + 400
  });
  assert.equal(outOfOrder.state.arms.hold7.positions[0].pendingExit.reason,
    "executable_depth_unavailable");
  assert.equal(outOfOrder.state.arms.hold7.positions[0].pendingExit.lastObservedAt, due + 400);
});

test("reads every committed discovery event from one validated pinned generation", async () => {
  const timestamp = at(10_000);
  const found = detection(eventId("5"));
  const archive = gzipSync(Buffer.from(JSON.stringify([found])));
  const archiveName = `spot-discovery-events-${createHash("sha256").update(archive).digest("hex")}.json.gz`;
  const reportBytes = Buffer.from(JSON.stringify({
    schemaVersion: 1, observedAt: timestamp, coverage: {status: "complete"},
    signalCount: 1, signals: []
  }));
  const stateBytes = gzipSync(Buffer.from(JSON.stringify({
    format: 1, state: {schemaVersion: 1, updatedAt: timestamp}, archives: [archiveName]
  })));
  const blobId = bytes => createHash("sha1")
    .update(`blob ${bytes.length}\0`).update(bytes).digest("hex");
  const blobIds = {
    report: blobId(reportBytes), state: blobId(stateBytes), archive: blobId(archive)
  };
  const files = new Map([
    [blobIds.report, reportBytes], [blobIds.state, stateBytes], [blobIds.archive, archive]
  ]);
  const treeId = "b".repeat(40);
  const refs = {
    "git/ref/heads/paper-dashboard-data": {object: {sha: "a".repeat(40)}},
    [`git/commits/${"a".repeat(40)}`]: {tree: {sha: treeId}},
    [`git/trees/${treeId}`]: {truncated: false, tree: [
      {path: "spot-discovery.json", type: "blob", mode: "100644", sha: blobIds.report},
      {path: "spot-discovery-state.json.gz", type: "blob", mode: "100644", sha: blobIds.state},
      {path: archiveName, type: "blob", mode: "100644", sha: blobIds.archive}
    ]}
  };
  const fetchImpl = async url => {
    const path = new URL(url).pathname.replace(/^\/repos\/owner\/repo\//, "");
    if (refs[path]) return {ok: true, json: async () => refs[path]};
    const bytes = files.get(path.split("/").at(-1));
    if (!bytes) return {ok: false, status: 404};
    return {ok: true, json: async () => ({
      sha: path.split("/").at(-1), encoding: "base64", size: bytes.length,
      content: bytes.toString("base64")
    })};
  };
  const read = await readDiscoverySnapshot({
    repo: "owner/repo", token: "test-token", now: 10_100, fetchImpl
  });
  assert.equal(read.status, "complete");
  assert.equal(read.generation, "a".repeat(40));
  assert.deepEqual(read.events.map(row => row.eventId), [found.eventId]);
});

test("blob base64 validation handles large allowed inputs without a grouped-regexp overflow", async () => {
  const generation = "a".repeat(40);
  const treeId = "b".repeat(40);
  const blobId = bytes => createHash("sha1")
    .update(`blob ${bytes.length}\0`).update(bytes).digest("hex");
  const reportBytes = Buffer.from(JSON.stringify({
    schemaVersion: 1, observedAt: at(10_000), coverage: {status: "complete"},
    signalCount: 0, signals: [], padding: "x".repeat(12 * 1024 * 1024)
  }));
  const stateBytes = Buffer.from(JSON.stringify({
    schemaVersion: 1, updatedAt: at(10_000), baselineAt: at(10_000), assets: {}, signals: []
  }));
  const files = new Map([[blobId(reportBytes), reportBytes], [blobId(stateBytes), stateBytes]]);
  const refs = {
    "git/ref/heads/paper-dashboard-data": {object: {sha: generation}},
    [`git/commits/${generation}`]: {tree: {sha: treeId}},
    [`git/trees/${treeId}`]: {truncated: false, tree: [
      {path: "spot-discovery.json", type: "blob", mode: "100644", sha: blobId(reportBytes)},
      {path: "spot-discovery-state.json", type: "blob", mode: "100644", sha: blobId(stateBytes)}
    ]}
  };
  const fetchImpl = async url => {
    const path = new URL(url).pathname.replace(/^\/repos\/owner\/repo\//, "");
    if (refs[path]) return {ok: true, json: async () => refs[path]};
    const bytes = files.get(path.split("/").at(-1));
    if (!bytes) return {ok: false, status: 404};
    return {ok: true, json: async () => ({sha: path.split("/").at(-1),
      encoding: "base64", size: bytes.length, content: bytes.toString("base64")})};
  };
  const read = await readDiscoverySnapshot({
    repo: "owner/repo", token: "test-token", now: 10_100, fetchImpl
  });
  assert.equal(read.status, "complete");
  assert.deepEqual(read.events, []);
});

test("publisher reloads after a concurrent branch update and commits state/report atomically", async () => {
  let head = "a".repeat(40);
  let attempts = 0;
  const expectedHeads = [];
  const publishedPaths = [];
  const fetchImpl = async (url, options = {}) => {
    const parsed = new URL(url);
    if (parsed.pathname.endsWith("/graphql")) {
      const request = JSON.parse(options.body);
      expectedHeads.push(request.variables.input.expectedHeadOid);
      const paths = request.variables.input.fileChanges.additions.map(row => row.path).sort();
      publishedPaths.push(paths);
      assert.equal(paths.filter(path => path.startsWith("emerging-spot-paper-depth-")).length, 1);
      assert.ok(paths.includes("emerging-spot-paper-state.json"));
      assert.ok(paths.includes("emerging-spot-paper.json"));
      attempts++;
      if (attempts === 1) {
        head = "b".repeat(40);
        return {ok: true, json: async () => ({errors: [{message: "expected head moved"}]})};
      }
      return {ok: true, json: async () => ({
        data: {createCommitOnBranch: {commit: {oid: "c".repeat(40)}}}
      })};
    }
    const path = parsed.pathname.replace(/^\/repos\/owner\/repo\//, "");
    if (path === "git/ref/heads/paper-dashboard-data") {
      return {ok: true, json: async () => ({object: {sha: head}})};
    }
    if (path.startsWith("git/commits/")) {
      return {ok: true, json: async () => ({tree: {sha: `${head[0]}1`.padEnd(40, "0")}})};
    }
    if (path.startsWith("git/trees/")) {
      return {ok: true, json: async () => ({truncated: false, tree: []})};
    }
    return {ok: false, status: 404};
  };
  const result = await runHost({repo: "owner/repo", token: "test-token", now: 50_000, fetchImpl});
  assert.deepEqual(expectedHeads, ["a".repeat(40), "b".repeat(40)]);
  assert.equal(publishedPaths[0].length, 3);
  assert.equal(publishedPaths[1].length, 3);
  assert.notEqual(publishedPaths[0].find(path => path.includes("-depth-")),
    publishedPaths[1].find(path => path.includes("-depth-")));
  assert.equal(result.publishedGeneration, "c".repeat(40));
  assert.equal(result.report.source.status, "unavailable");
  assert.deepEqual(result.report.counts, {detected: 0, awaitingQuote: 0, paperOpened: 0, pendingExit: 0});
});

test("scanner completions process each five-minute slot once and initialize the connected feed idle", async () => {
  const mock = hostFetchFixture(null, 10_000, null, []);
  const run = (now, started) => runHost({repo: "owner/repo", token: "test-token", now,
    clock: () => now, scannerCreatedAt: at(started), fetchImpl: mock.fetchImpl,
    quoteProvider: () => assert.fail("no candidate or holding")});
  const first = await run(600_200, 600_000);
  assert.equal(first.report.quoteFeed.status, "idle");
  assert.equal(first.report.quoteFeed.reason, "no_quote_requested");
  assert.equal(mock.published().filter(row => row.path.includes("-depth-")).length, 1);
  assert.deepEqual(mock.published().find(row => row.path.includes("-depth-")).body.observations, []);
  const head = mock.head();
  assert.equal((await run(655_000, 650_000)).skipped, "scanner_slot_already_processed");
  assert.equal((await run(660_000, 300_000)).skipped, "scanner_slot_already_processed");
  assert.equal(mock.head(), head);
  assert.equal((await run(900_200, 900_000)).report.counts.detected, 0);
  assert.notEqual(mock.head(), head);
});

test("existing holdings receive a fresh book before a long pending-candidate queue", async () => {
  const backlog = Array.from({length: 24}, (_, i) => {
    const id = "asset-" + i;
    return detection(eventId((i + 1).toString(16)), {id, assetIdentity: {provider: "coingecko", id}});
  });
  const held = backlog.at(-1);
  const baseTime = 20_000;
  const prior = advanceForwardPaper({now: baseTime, snapshot: snapshot("2", 1_000, backlog),
    quotes: [quote(held.eventId, baseTime - 300, {canonicalAssetId: held.id,
      marketMapping: {...market(baseTime - 400), canonicalAssetId: held.id}})]}).state;
  assert.equal(prior.arms.hold7.positions[0].assetId, held.id);
  const mock = hostFetchFixture(null, baseTime, prior, []);
  const attempts = [];
  await runHost({repo: "owner/repo", token: "test-token", now: baseTime + 1_000,
    clock: () => baseTime + 1_100, fetchImpl: mock.fetchImpl,
    quoteProvider: id => {
      attempts.push(id);
      return {status: "unavailable", reasonCode: "no_verified_okx_usdc_market"};
    }});
  assert.equal(attempts[0], held.id);
  assert.equal(attempts.length, 8);
  assert.equal(new Set(attempts).size, attempts.length);
});

test("archived discovery includes detections outside the eight-asset quote budget", async () => {
  const events = Array.from({length: 9}, (_, index) => {
    const id = "band-asset-" + index;
    return detection(eventId(String(index)), {id, assetIdentity: {id, provider: "coingecko"}});
  });
  const mock = hostFetchFixture(null, 30_000, null, events);
  const run = now => runHost({repo: "owner/repo", token: "test-token", now, clock: () => now,
    fetchImpl: mock.fetchImpl,
    quoteProvider: () => ({status: "unavailable", reasonCode: "provider_rate_limited"})});
  const first = await run(30_100);
  const [start] = mock.depthArchives();
  const firstManifest = decodeRecordedDepthArchive(start.bytes, start.path);
  assert.equal(firstManifest.observations.length, 8);
  assert.deepEqual(firstManifest.run.events.map(event => event.eventId), events.map(event => event.eventId));
  const replay = replayRecordedDepth(firstManifest);
  assert.equal(replay.report.counts.detected, 9);
  assert.deepEqual(replay.report, first.report);

  const second = await run(35_100);
  const [, next] = mock.depthArchives();
  const nextManifest = decodeRecordedDepthArchive(next.bytes, next.path);
  assert.deepEqual(nextManifest.run.events, []);
  assert.equal(nextManifest.checkpoint, null);
  assert.throws(() => replayRecordedDepth(nextManifest), /CHECKPOINT_REQUIRED/);
  assert.throws(() => replayRecordedDepth(nextManifest, createForwardState()), /SEQUENCE_MISMATCH/);
  assert.deepEqual(replayRecordedDepth(nextManifest, replay.state).report, second.report);
});

test("rollout replay restores cash, held and pending events when discovery is unavailable", async () => {
  const held = detection(eventId("1"));
  const pending = detection(eventId("2"), {id: "other", assetIdentity: {id: "other", provider: "coingecko"}});
  const prior = advanceForwardPaper({now: 10_400, snapshot: snapshot("2", 10_000, [held, pending]),
    quotes: [quote(held.eventId, 10_100)]}).state;
  const mock = hostFetchFixture(null, 20_000, prior, []);
  const fetchImpl = async (url, options) => {
    const response = await mock.fetchImpl(url, options);
    if (!String(url).includes("/git/trees/")) return response;
    const tree = await response.json();
    return {ok: true, json: async () => ({...tree, tree: tree.tree.filter(
      entry => entry.path !== "spot-discovery.json")})};
  };
  const time = 20_100;
  const result = await runHost({repo: "owner/repo", token: "test-token", now: time,
    clock: () => time, fetchImpl,
    quoteProvider: () => ({status: "unavailable", reasonCode: "public_data_unavailable"})});
  const [start] = mock.depthArchives();
  const manifest = decodeRecordedDepthArchive(start.bytes, start.path);
  assert.equal(manifest.run.snapshotReason, "missing_committed_discovery_snapshot");
  assert.deepEqual(manifest.run.events, []);
  const replay = replayRecordedDepth(manifest);
  assert.deepEqual(replay.report, result.report);
  assert.equal(replay.report.arms.hold7.open, 1);
  assert.equal(replay.report.arms.hold7.cash, prior.arms.hold7.cash);
  assert.equal(replay.report.counts.awaitingQuote, 1);
});

test("host maps a genuine discovery event through mocked OKX I/O into paired USDC paper entries", async () => {
  const generated = detection(eventId("9"));
  const time = 10_000;
  const mock = hostFetchFixture(generated, time, legacyUsdtState(generated, time));
  const calls = [];
  const result = await runHost({
    repo: "owner/repo", token: "test-token", now: time + 100, fetchImpl: mock.fetchImpl,
    clock: () => time + 200,
    quoteProvider: async (assetId, options) => {
      calls.push({assetId, options});
      return quote(generated.eventId, time + 50);
    }
  });
  assert.deepEqual(calls, [{assetId: "new-asset", options: {now: time + 100, quoteCurrency: "USDC"}}]);
  assert.deepEqual(result.report.counts, {detected: 1, awaitingQuote: 0, paperOpened: 1, pendingExit: 0});
  assert.equal(result.report.settlementCurrency, "USDC");
  assert.equal(result.report.quoteFeed.regionalAvailability, "public_eea_instrument_live");
  assert.equal(result.report.quoteFeed.accountEligibility, "unverified");
  assert.equal(result.report.arms.hold7.open, 1);
  assert.ok(result.report.arms.hold7.cash < 1_000 && result.report.arms.hold7.cash > 900);
  assert.deepEqual(mock.published().map(row => row.path).filter(path =>
    !path.includes("-ledger-") && !path.includes("-depth-")).sort(),
  ["emerging-spot-paper-state.json", "emerging-spot-paper.json"]);
  const persisted = mock.published().find(row => row.path === "emerging-spot-paper-state.json").body;
  assert.equal(persisted.schema, "EMERGING_SPOT_PAPER_FORWARD_V2");
  assert.equal(persisted.depthArchives.length, 1);
  const depthArchive = mock.published().find(row => row.path.includes("-depth-")).body;
  assert.equal(depthArchive.observations[0].status, "usable");
  assert.equal(depthArchive.observations[0].eventId, generated.eventId);
  const archived = mock.published().find(row => row.path.includes("-ledger-")).body.records;
  assert.equal(archived.filter(row => row.type === "detection").length, 1);
  assert.ok(archived.some(row => row.type === "journal" &&
    row.row.type === "paper_account_reset" &&
    row.row.fromCurrency === "USDT" && row.row.toCurrency === "USDC"));
  assert.ok(archived.some(row => row.type === "journal" &&
    row.row.type === "paired_paper_entry"));
  assert.equal(persisted.arms.hold7.positions[0].market, "NEW-USDC");
  assert.equal(persisted.arms.hold7.positions[0].enteredAt, time + 200);
  const priorArchive = persisted.ledgerArchives[0];
  await runHost({repo: "owner/repo", token: "test-token", now: time + 400,
    clock: () => time + 400, fetchImpl: mock.fetchImpl,
    quoteProvider: async () => quote(generated.eventId, time + 250)});
  assert.ok(mock.publishedDeletions().includes(priorArchive));
  assert.equal(mock.currentTree().filter(row => row.path.includes("-ledger-")).length, 1);
});

test("archived host depth replays the same paired entry and exit from allowlisted observations", async () => {
  const generated = detection(eventId("b"));
  const time = 25_000;
  const mock = hostFetchFixture(generated, time);
  const result = await runHost({repo: "owner/repo", token: "test-token", now: time + 100,
    clock: () => time + 200, fetchImpl: mock.fetchImpl,
    quoteProvider: async () => quote(generated.eventId, time + 50,
      {providerExtra: "must-not-be-persisted"})});
  const archived = mock.published().find(row => row.path.includes("-depth-"));
  const manifest = decodeRecordedDepthArchive(archived.bytes, archived.path);
  const observation = manifest.observations[0];
  assert.equal(observation.status, "usable");
  assert.equal(observation.eventId, generated.eventId);
  assert.equal(observation.source, "okx-eea-public-depth");
  assert.equal(observation.sourceTime, time + 50);
  assert.equal(observation.receivedAt, time + 150);
  assert.deepEqual(observation.bids, [[9.9, 100]]);
  assert.deepEqual(observation.asks, [[10, 100]]);
  assert.equal(observation.marketMapping.instrument, "NEW-USDC");
  assert.equal(observation.providerExtra, undefined);

  const replayed = replayRecordedDepth(manifest);
  const forwardEntry = mock.published().find(row => row.path.includes("-ledger-")).body.records
    .find(row => row.type === "journal" && row.row.type === "paired_paper_entry").row;
  const replayedEntry = replayed.state.journal.find(row => row.type === "paired_paper_entry");
  assert.deepEqual(replayedEntry, forwardEntry);
  assert.equal(replayed.report.arms.hold7.cash, result.report.arms.hold7.cash);
  assert.equal(replayed.report.arms.hold7.open, result.report.arms.hold7.open);
  const directory = await mkdtemp(join(tmpdir(), "emerging-depth-replay-"));
  try {
    const archivePath = join(directory, archived.path);
    await writeFile(archivePath, archived.bytes);
    const cliResult = await replayRecordedArchives([archivePath]);
    assert.equal(cliResult.report.arms.hold7.cash, result.report.arms.hold7.cash);
  } finally {
    await rm(directory, {recursive: true, force: true});
  }

  const exitTime = time + 200 + 7 * DAY;
  const exited = await runHost({repo: "owner/repo", token: "test-token", now: exitTime + 100,
    clock: () => exitTime + 200, fetchImpl: mock.fetchImpl,
    quoteProvider: async () => quote(generated.eventId, exitTime)});
  assert.equal(exited.report.arms.hold7.closed, 1);
  const sequence = mock.depthArchives();
  assert.equal(sequence.length, 2);
  const replayDirectory = await mkdtemp(join(tmpdir(), "emerging-depth-sequence-"));
  try {
    const paths = [];
    for (const archive of sequence) {
      const path = join(replayDirectory, archive.path);
      await writeFile(path, archive.bytes);
      paths.push(path);
    }
    await assert.rejects(replayRecordedArchives([paths[0], paths[0]]), /DUPLICATE_RECORDED_GENERATION/);
    const replayedExit = await replayRecordedArchives(paths);
    assert.deepEqual(replayedExit.report.arms.hold7.lastExit,
      exited.report.arms.hold7.lastExit);
  } finally {
    await rm(replayDirectory, {recursive: true, force: true});
  }
});

test("host keeps a provider-unmapped signal pending and records no synthetic entry", async () => {
  const generated = detection(eventId("a"));
  const time = 20_000;
  const mock = hostFetchFixture(generated, time);
  const result = await runHost({
    repo: "owner/repo", token: "test-token", now: time + 100, fetchImpl: mock.fetchImpl,
    clock: () => time + 100,
    quoteProvider: async () => ({status: "unavailable",
      reasonCode: "no_verified_okx_usdc_market"})
  });
  assert.deepEqual(result.report.counts, {detected: 1, awaitingQuote: 1, paperOpened: 0, pendingExit: 0});
  assert.equal(result.report.arms.hold7.cash, 1_000);
  assert.equal(result.report.quoteFeed.reason, "no_verified_okx_usdc_market");
  const depth = mock.published().find(row => row.path.includes("-depth-")).body.observations[0];
  assert.equal(depth.status, "unavailable");
  assert.equal(depth.reasonCode, "no_verified_okx_usdc_market");
  assert.equal(depth.bids, undefined);
  const persisted = mock.published().find(row => row.path === "emerging-spot-paper-state.json").body;
  const archived = mock.published().find(row => row.path.includes("-ledger-")).body.records;
  assert.equal(archived.some(row => row.type === "journal" &&
    row.row.type === "paired_paper_entry"), false);
});

test("unavailable depth is retried once per new scanner slot and empty slots are archived", async () => {
  const generated = detection(eventId("c"));
  const time = 300_000;
  const mock = hostFetchFixture(generated, time);
  const first = await runHost({repo: "owner/repo", token: "test-token", now: time + 100,
    clock: () => time + 100, scannerCreatedAt: at(time), fetchImpl: mock.fetchImpl,
    quoteProvider: async () => ({status: "unavailable", reasonCode: "stale_or_future_book"})});
  const unavailable = mock.published().find(row => row.path.includes("-depth-"));
  assert.equal(unavailable.body.observations[0].status, "unavailable");
  assert.equal(first.report.counts.paperOpened, 0);
  const committedHead = mock.head();
  const duplicate = await runHost({repo: "owner/repo", token: "test-token", now: time + 200,
    clock: () => time + 200, scannerCreatedAt: at(time), fetchImpl: mock.fetchImpl,
    quoteProvider: () => assert.fail("duplicate scanner slot must not request depth")});
  assert.equal(duplicate.skipped, "scanner_slot_already_processed");
  assert.equal(mock.head(), committedHead);

  const retryTime = time + 300_000;
  const retried = await runHost({repo: "owner/repo", token: "test-token", now: retryTime + 100,
    clock: () => retryTime + 200, scannerCreatedAt: at(retryTime), fetchImpl: mock.fetchImpl,
    quoteProvider: async () => quote(generated.eventId, retryTime + 50)});
  assert.equal(retried.report.counts.paperOpened, 1);
  const usable = mock.published().find(row => row.path.includes("-depth-"));
  assert.equal(usable.body.observations[0].status, "usable");
  assert.notEqual(usable.path, unavailable.path);
  assert.equal(mock.currentTree().filter(row => row.path.includes("-depth-")).length, 2);

  const emptyMock = hostFetchFixture(null, retryTime, null, []);
  await runHost({repo: "owner/repo", token: "test-token", now: retryTime + 500,
    clock: () => retryTime + 500, fetchImpl: emptyMock.fetchImpl,
    quoteProvider: () => assert.fail("an empty observation slot must not request depth")});
  const empty = emptyMock.published().find(row => row.path.includes("-depth-"));
  assert.deepEqual(empty.body.observations, []);
});

test("legacy USDT state with prior fills is rejected rather than parity-converted", () => {
  const state = legacyUsdtState(detection(), 30_000);
  state.arms.hold7.positions.push({eventId: eventId("b")});
  assert.throws(() => prepareForwardState(state), /LEGACY_FORWARD_STATE_NOT_MIGRATABLE/);
});

test("host archives long-run detection history and reloads it under bounded GitHub payload limits", async () => {
  const events = Array.from({length: 25_920}, (_, index) =>
    detection(eventId(String(index))));
  const time = 1_000;
  const mock = hostFetchFixture(events[0], time, null, events);
  const quoteProvider = async () => ({status: "unavailable",
    reasonCode: "no_verified_okx_usdc_market"});
  const first = await runHost({repo: "owner/repo", token: "test-token", now: time + 100,
    clock: () => time + 100, fetchImpl: mock.fetchImpl, quoteProvider});
  assert.equal(first.report.counts.detected, events.length);
  assert.equal(first.report.counts.awaitingQuote, events.length);
  assert.ok(mock.publishedRequestBytes() < 12 * 1024 * 1024);
  const storedState = mock.published().find(row =>
    row.path === "emerging-spot-paper-state.json").body;
  assert.deepEqual(storedState.detections, {});
  assert.deepEqual(storedState.journal, []);
  assert.ok(storedState.ledgerArchives.length > 1);
  assert.equal(mock.published().reduce((sum, row) =>
    sum + (row.path.includes("-ledger-") ? row.body.records.length : 0), 0),
  events.length * 2);

  const second = await runHost({repo: "owner/repo", token: "test-token", now: time + 200,
    clock: () => time + 200, fetchImpl: mock.fetchImpl, quoteProvider});
  assert.equal(second.report.counts.detected, events.length);
  assert.equal(second.report.counts.awaitingQuote, events.length);
  assert.equal(mock.published().filter(row => row.path.includes("-depth-")).length, 1);
  assert.deepEqual(mock.published().map(row => row.path).sort(),
    [mock.published().find(row => row.path.includes("-depth-")).path,
      "emerging-spot-paper-state.json", "emerging-spot-paper.json"].sort());
  assert.deepEqual(mock.published().find(row =>
    row.path === "emerging-spot-paper-state.json").body.ledgerArchives,
  storedState.ledgerArchives);
  assert.equal(mock.published().find(row =>
    row.path === "emerging-spot-paper-state.json").body.depthArchives.length, 2);
});

test("partial exit depth is valued only for its sellable lots; late recovery exposes measured wait", () => {
  const event = detection();
  const baseline = advanceForwardPaper({snapshot: snapshot("1", 1_000, [event]), now: 1_200});
  assert.equal(baseline.report.arms.hold7.lastExit, null);
  assert.deepEqual(baseline.report.arms.hold7.holdings, []);
  const opened = applyQuote(baseline.state, event, 2_000);
  const position = opened.state.arms.hold7.positions[0];
  const due = position.enteredAt + 7 * DAY;
  const partial = applyQuote(opened.state, event, due, {bids: [[9.9, 2], [9.8, 1]]});
  const holding = partial.report.arms.hold7.holdings[0];
  const sale = holding.exitDepth;
  assert.equal(sale.heldQuantity, position.quantity);
  assert.equal(sale.sellableQuantity, 3);
  assert.equal(sale.fullSize, false);
  assert.equal(sale.reason, "insufficient_full_size_bid");
  assert.equal(sale.lotDust, 0);
  assert.equal(sale.netProceeds, (9.9 * 2 + 9.8) * (1 - 0.002));
  assert.equal(partial.report.arms.hold7.netEquity, null);
  assert.equal(partial.report.arms.hold7.closed, 0);
  assert.equal(partial.report.pendingExits[0].rightCensored, true);
  assert.equal(partial.report.pendingExits[0].waitingMs, 200);
  const unavailable = applyQuote(partial.state, event, due + 4_000, {
    status: "unavailable", reasonCode: "no_verified_okx_usdc_market"});
  assert.equal(unavailable.report.arms.hold7.holdings[0].exitDepth.sellableQuantity, null);
  assert.equal(unavailable.report.arms.hold7.holdings[0].exitDepth.reason, "no_verified_okx_usdc_market");
  const recovered = applyQuote(unavailable.state, event, due + 6_000);
  const exit = recovered.report.arms.hold7.lastExit;
  assert.equal(exit.firstSufficientBidReceivedAt, due + 6_100);
  assert.equal(exit.bidDelayMs, 6_100);
  assert.equal(exit.fillDelayMs, 6_200);
  assert.equal(exit.previousGapReason, "no_verified_okx_usdc_market");
  assert.equal(exit.rightCensored, false);
  assert.equal(recovered.report.arms.hold7.closed, 1);
  assert.deepEqual(recovered.state.journal.find(x => x.type === "paper_exit").exitTiming.dueAt, due);
});

test("exit-depth distinguishes dust from missing bids and expires old observations", () => {
  const event = detection();
  const initial = advanceForwardPaper({snapshot: snapshot("1", 1_000, [event]), now: 1_100});
  const opened = applyQuote(initial.state, event, 2_000);
  const dust = applyQuote(opened.state, event, 2_500, {stepSize: 1, minimumQuantity: 1});
  const data = dust.report.arms.hold7.holdings[0].exitDepth;
  assert.equal(data.reason, "untradeable_lot_dust");
  assert.equal(data.sellableQuantity, Math.floor(data.heldQuantity));
  assert.equal(data.lotDust, data.heldQuantity - data.sellableQuantity);
  assert.equal(dust.report.arms.hold7.netEquity, null);
  const stale = advanceForwardPaper({state: dust.state, now: 30_000}).report.arms.hold7.holdings[0];
  assert.equal(stale.exitDepth.reason, "stale_quote");
  assert.equal(stale.exitDepth.netProceeds, null);
});

test("immutable previous depth page survives a rollover, publication retry and duplicate slot", async () => {
  const generated = detection();
  const time = 600_000;
  const mock = hostFetchFixture(generated, time);
  const options = {repo: "owner/repo", token: "test", fetchImpl: mock.fetchImpl,
    depthPageLimits: {count: 1, compressedBytes: 128_000_000, rawBytes: 128_000_000}};
  const first = await runHost({...options, now: time, scannerCreatedAt: at(time),
    clock: () => time + 200, quoteProvider: async () => quote(generated.eventId, time)});
  assert.equal(first.report.counts.paperOpened, 1);
  const priorArchive = mock.depthArchives()[0].path;
  const exitTime = time + 7 * DAY + 300_000;
  let conflicts = 0;
  const nextOptions = {...options, now: exitTime, scannerCreatedAt: at(exitTime),
    clock: () => exitTime + 200, quoteProvider: async () => quote(generated.eventId, exitTime),
    fetchImpl: (url, request) => {
      if (url.endsWith("/graphql") && conflicts++ === 0) {
        return {ok: true, json: async () => ({errors: [{message: "head changed"}]})};
      }
      return mock.fetchImpl(url, request);
    }};
  const second = await runHost(nextOptions);
  assert.equal(second.report.arms.hold7.closed, 1);
  assert.equal(conflicts, 2);
  assert.ok(mock.publishedDeletions().includes(priorArchive));
  assert.equal(mock.depthArchives().length, 1);
  const api = async path => (await mock.fetchImpl("https://api.github.com/repos/owner/repo/git/" + path)).json();
  const manifests = [];
  let generation = second.publishedGeneration;
  while (generation) {
    const {tree} = await api("commits/" + generation);
    const entries = (await api("trees/" + tree.sha)).tree;
    const bytes = async path => Buffer.from((await api("blobs/" +
      entries.find(entry => entry.path === path).sha)).content, "base64");
    const state = JSON.parse(await bytes("emerging-spot-paper-state.json"));
    assert.equal(state.depthArchives.length, 1);
    const name = state.depthArchives[0];
    manifests.unshift(decodeRecordedDepthArchive(await bytes(name), name));
    if (generation === second.publishedGeneration) {
      assert.equal(state.depthArchivePreviousGeneration, first.publishedGeneration);
    }
    generation = state.depthArchivePreviousGeneration;
  }
  assert.equal(manifests.length, 2);
  const replay = replayRecordedDepth(manifests[1], replayRecordedDepth(manifests[0]).state);
  assert.deepEqual(replay.report.arms.hold7.lastExit, second.report.arms.hold7.lastExit);
  assert.equal((await runHost(nextOptions)).skipped, "scanner_slot_already_processed");
  assert.equal(mock.head(), second.publishedGeneration);
});

test("archived forward paper skips a pending entry when a full book arrives", () => {
  const found = detection(eventId("1"));
  const first = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]), now: 1_200
  });
  const result = advanceForwardPaper({state: first.state, snapshot: snapshot("2", 2_100, [found]),
    quotes: [quote(found.eventId, 2_100)], now: 2_300, allowEntries: false});
  assert.equal(result.report.counts.paperOpened, 0);
  assert.equal(result.report.arms.hold7.cash, 1_000);
});
