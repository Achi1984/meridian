import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {gzipSync} from "node:zlib";
import {advanceForwardPaper, createForwardState, SETTLEMENT_CURRENCY} from
  "../scripts/emerging-spot-paper/forward.mjs";
import {readDiscoverySnapshot, runHost} from "../scripts/emerging-spot-paper/host.mjs";

const DAY = 86_400_000;
const eventId = suffix => `discovery-${suffix.padStart(64, "0")}`;
const at = value => new Date(value).toISOString();
const market = observedAt => ({
  exchange: "binance", symbol: "NEWUSDT", base: "NEW", quote: "USDT",
  identitySource: "coingecko-binance-ticker", observedAt: at(observedAt)
});
const detection = (id = eventId("1"), options = {}) => ({
  version: 1, eventId: id, id: "new-asset", type: "new", rank: 350, band: "top500",
  detectedAt: at(1_000), firstObservedAt: at(1_000), assetFirstObservedAt: at(1_000),
  rankObservedAt: at(1_000), reason: "New to complete ranked universe",
  detectionCriteria: {entry: "new"},
  assetIdentity: {provider: "coingecko", id: "new-asset"},
  market: market(1_000), marketStatus: "verified", ...options
});
const snapshot = (generation, observedAt, events, readAt = observedAt + 1) => ({
  generation: generation.padStart(40, "0"), observedAt: at(observedAt),
  readAt, status: "complete", events
});
const quote = (id, sourceTime, options = {}) => ({
  eventId: id, canonicalAssetId: "new-asset", venue: "binance",
  identitySource: "coingecko-binance-ticker", market: "NEWUSDT", base: "NEW",
  quoteCurrency: SETTLEMENT_CURRENCY, status: "active",
  sourceTime, receivedAt: sourceTime + 100, tickSize: 0.01,
  stepSize: 0.01, minimumQuantity: 0.01,
  bids: [[9.9, 100]], asks: [[10, 100]], ...options
});
const applyQuote = (state, event, time, options = {}) => advanceForwardPaper({
  state, snapshot: snapshot("2", time, [event], time + 200),
  quotes: [quote(event.eventId, time, options)], now: time + 200
});

test("detection is durable and pending until a later source-timestamped full-size quote", () => {
  const found = detection(eventId("1"), {market: null, marketStatus: "unknown"});
  const first = advanceForwardPaper({
    state: createForwardState(), snapshot: snapshot("1", 1_000, [found]), now: 1_200
  });
  assert.deepEqual(first.report.counts, {detected: 1, awaitingQuote: 1, paperOpened: 0, pendingExit: 0});
  assert.equal(first.state.detections[found.eventId].pending.reasonCode, "canonical_market_unverified");
  assert.equal(first.report.arms.hold7.cash, 1_000);

  const mapped = detection(found.eventId, {market: market(2_000)});
  const opened = applyQuote(first.state, mapped, 2_100);
  assert.deepEqual(opened.report.counts, {detected: 1, awaitingQuote: 0, paperOpened: 1, pendingExit: 0});
  assert.equal(opened.report.settlementCurrency, "USDT");
  assert.equal(opened.report.quoteFeed.status, "unavailable");
  const fill = opened.state.journal.find(row => row.type === "paired_paper_entry");
  assert.equal(fill.detectedAt, 1_000);
  assert.equal(fill.enteredAt, 2_100);
  assert.equal(fill.observationAgeMs, 1_200);
  assert.equal(fill.timeToEntryMs, 1_100);
  assert.equal(fill.costPolicy, "EMERGING_SPOT_MODELED_TAKER_FEE_V1");
  const lotUnits = opened.state.arms.hold7.positions[0].quantity / 0.01;
  assert.ok(Math.abs(lotUnits - Math.round(lotUnits)) < 1e-8);
  assert.equal(opened.report.arms.hold7.holdings[0].valuationType, "full_size_bid");
  assert.notEqual(opened.report.arms.hold7.netEquity, null);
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
    const refreshed = detection(found.eventId, {market: market(due + 10)});
    const retried = advanceForwardPaper({
      state: dropout.state, snapshot: snapshot("2", due, []), now: due + 200
    });
    assert.equal(retried.state.journal.filter(row =>
      row.type === "pending_exit" && row.policy === `hold${days}`).length, 1);
    const updated = advanceForwardPaper({
      state: retried.state, snapshot: snapshot("3", due + 1_000, []), now: due + 1_200
    });
    assert.equal(updated.state.arms[`hold${days}`].positions[0].pendingExit.lastObservedAt, due + 1_000);
    assert.equal(updated.state.journal.filter(row =>
      row.type === "pending_exit_update" && row.policy === `hold${days}`).length, 1);
    const closed = applyQuote(updated.state, refreshed, due + 2_000);
    assert.equal(closed.state.arms[`hold${days}`].positions.length, 0);
    assert.equal(closed.state.arms[`hold${days}`].closed[0].exitedAt, due + 2_000);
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
  const noExit = applyQuote(opened.state, detection(found.eventId, {
    market: market(beforeMaturityAt)
  }), beforeMaturityAt, {
    bids: [[7.9, 100]], asks: [[8, 100]]
  });
  assert.equal(noExit.state.arms.trend.positions.length, 1);
  const exitAt = enteredAt + 7 * DAY;
  const exit = applyQuote(noExit.state, detection(found.eventId, {
    market: market(exitAt)
  }), exitAt, {bids: [[7.9, 100]], asks: [[8, 100]]});
  assert.equal(exit.state.arms.trend.positions.length, 0);
  assert.equal(exit.state.arms.trend.closed[0].exitedAt, exitAt);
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
    snapshot: snapshot("3", due + 200, [detection(found.eventId, {
      market: market(due + 20)
    })]),
    quotes: [staleQuote], now: due + 400
  });
  assert.equal(outOfOrder.state.arms.hold7.positions[0].pendingExit.reason,
    "executable_depth_unavailable");
  assert.equal(outOfOrder.state.arms.hold7.positions[0].pendingExit.lastObservedAt, due + 200);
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

test("publisher reloads after a concurrent branch update and commits state/report atomically", async () => {
  let head = "a".repeat(40);
  let attempts = 0;
  const expectedHeads = [];
  const fetchImpl = async (url, options = {}) => {
    const parsed = new URL(url);
    if (parsed.pathname.endsWith("/graphql")) {
      const request = JSON.parse(options.body);
      expectedHeads.push(request.variables.input.expectedHeadOid);
      const paths = request.variables.input.fileChanges.additions.map(row => row.path).sort();
      assert.deepEqual(paths, ["emerging-spot-paper-state.json", "emerging-spot-paper.json"]);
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
  assert.equal(result.publishedGeneration, "c".repeat(40));
  assert.equal(result.report.source.status, "unavailable");
  assert.deepEqual(result.report.counts, {detected: 0, awaitingQuote: 0, paperOpened: 0, pendingExit: 0});
});
