import {createHash} from "node:crypto";
import {gunzipSync, gzipSync} from "node:zlib";
import {advanceForwardPaper, createForwardState, forwardQuoteFingerprint, isUsableForwardQuote} from "./forward.mjs";

export const RECORDED_DEPTH_SCHEMA = "EMERGING_SPOT_PAPER_RECORDED_DEPTH_V1";
export const RECORDED_DEPTH_PREFIX = "emerging-spot-paper-depth-";
const archiveNames = new WeakMap();
const SOURCE = "okx-eea-public-depth";
const MAX_ARCHIVE_BYTES = 1_000_000;
const MAX_ARCHIVE_RAW_BYTES = 64_000_000;
const MAX_LEVELS = 400;
const EVENT_FIELDS = ["version", "eventId", "id", "type", "rank", "band", "detectedAt",
  "firstObservedAt", "assetFirstObservedAt", "rankObservedAt", "reason",
  "detectionCriteria", "assetIdentity"];
const QUOTE_FIELDS = ["canonicalAssetId", "venue", "market", "base", "quoteCurrency",
  "identitySource", "sourceTime", "receivedAt", "tickSize", "stepSize", "minimumQuantity",
  "bids", "asks", "bookAgeMs", "regionalAvailability", "accountEligibility"];
const MAPPING_FIELDS = ["provider", "canonicalAssetId", "venue", "instrument", "base",
  "quoteCurrency", "identitySource", "observedAt", "regionalAvailability", "accountEligibility"];
const FEE_FIELDS = ["policy", "version", "feeBpsPerSide", "status", "currency"];
const EVENT_ID = /^discovery-[a-f0-9]{64}$/;
const GIT_SHA = /^[a-f0-9]{40}$/;
const isRecord = value => value !== null && typeof value === "object" && !Array.isArray(value);
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
const pick = (source, fields) => Object.fromEntries(fields.filter(key =>
  Object.hasOwn(source, key)).map(key => [key, source[key]]));

function assert(ok, code) {
  if (!ok) throw new Error(code);
}

function safeReason(value) {
  return typeof value === "string" && /^[a-z0-9_]{1,80}$/.test(value)
    ? value : "public_data_unavailable";
}

function quoteFromObservation(row) {
  const quote = {eventId: row.eventId,
    status: row.status === "unavailable" ? "unavailable" : "active"};
  if (row.status === "unavailable") quote.reasonCode = row.reasonCode;
  if (row.marketMapping) quote.marketMapping = row.marketMapping;
  for (const key of QUOTE_FIELDS) {
    if (Object.hasOwn(row, key)) quote[key] = row[key];
  }
  if (row.feeTreatment) quote.feeTreatment = row.feeTreatment;
  return quote;
}

function allowlistedObservation({event, quote}, now) {
  assert(isRecord(event) && EVENT_ID.test(event.eventId ?? ""), "INVALID_REPLAY_EVENT");
  assert(isRecord(quote) && quote.eventId === event.eventId, "INVALID_REPLAY_QUOTE_EVENT");
  const status = quote.status === "unavailable" ? "unavailable" :
    isUsableForwardQuote(event, quote, now) ? "usable" : "unusable";
  const observation = {
    event: pick(event, EVENT_FIELDS),
    eventId: event.eventId,
    status,
    source: SOURCE,
    reasonCode: status === "unavailable" ? safeReason(quote.reasonCode ?? quote.reason) :
      status === "unusable" ? "forward_quote_not_usable" : null,
    marketMapping: isRecord(quote.marketMapping)
      ? pick(quote.marketMapping, MAPPING_FIELDS) : null
  };
  for (const key of QUOTE_FIELDS) {
    if (Object.hasOwn(quote, key)) observation[key] = quote[key];
  }
  if (isRecord(quote.feeTreatment)) {
    observation.feeTreatment = pick(quote.feeTreatment, FEE_FIELDS);
  }
  if (status === "usable") {
    for (const side of ["bids", "asks"]) {
      assert(Array.isArray(observation[side]) && observation[side].length > 0 &&
        observation[side].length <= MAX_LEVELS &&
        observation[side].every(level => Array.isArray(level) && level.length === 2 &&
          level.every(value => Number.isFinite(value) && value > 0)),
      "INVALID_RECORDED_DEPTH_LEVELS");
    }
  }
  // Extra provider fields affect forward deduplication but do not belong in the archive.
  const originalId = forwardQuoteFingerprint(quote);
  if (originalId !== forwardQuoteFingerprint(quoteFromObservation(observation))) {
    observation.quoteId = originalId;
  }
  return observation;
}

export function encodeRecordedDepthArchive({snapshot, now, observations,
  priorState = createForwardState(), initialCheckpoint = !priorState.depthArchives.length}) {
  assert(isRecord(snapshot) && GIT_SHA.test(snapshot.generation ?? "") &&
    ["complete", "partial", "stale", "unavailable"].includes(snapshot.status) &&
    Number.isSafeInteger(now) && now >= 0 && Array.isArray(observations),
  "INVALID_RECORDED_DEPTH_RUN");
  const rows = observations.map(row => allowlistedObservation(row, now));
  assert(new Set(rows.map(row => row.eventId)).size === rows.length,
    "DUPLICATE_RECORDED_DEPTH_EVENT");
  const manifest = {
    schema: RECORDED_DEPTH_SCHEMA,
    format: 1,
    source: SOURCE,
    previousArchive: initialCheckpoint ? null : priorState.depthArchives.at(-1),
    checkpoint: initialCheckpoint ? pick(priorState, Object.keys(createForwardState())) : null,
    run: {
      snapshotGeneration: snapshot.generation,
      snapshotObservedAt: snapshot.observedAt ?? null,
      snapshotReadAt: snapshot.readAt,
      snapshotStatus: snapshot.status,
      snapshotReason: snapshot.reason ?? null,
      events: (snapshot.events ?? []).filter(event => !Object.hasOwn(priorState.detections, event.eventId))
        .map(event => pick(event, EVENT_FIELDS)),
      now
    },
    observations: rows
  };
  const raw = Buffer.from(JSON.stringify(manifest) + "\n", "utf8");
  assert(raw.length <= MAX_ARCHIVE_RAW_BYTES, "RECORDED_DEPTH_ARCHIVE_TOO_LARGE");
  const compressed = gzipSync(raw, {level: 9});
  assert(compressed.length <= MAX_ARCHIVE_BYTES, "RECORDED_DEPTH_ARCHIVE_TOO_LARGE");
  const name = RECORDED_DEPTH_PREFIX + digest(compressed) + ".json.gz";
  archiveNames.set(manifest, name);
  return {
    name,
    compressed,
    rawBytes: raw.length,
    manifest
  };
}

export function decodeRecordedDepthArchive(compressed, name = null) {
  assert(Buffer.isBuffer(compressed) && compressed.length <= MAX_ARCHIVE_BYTES,
    "RECORDED_DEPTH_ARCHIVE_TOO_LARGE");
  const expectedName = RECORDED_DEPTH_PREFIX + digest(compressed) + ".json.gz";
  if (name !== null) assert(name === expectedName, "RECORDED_DEPTH_ARCHIVE_HASH_MISMATCH");
  let manifest;
  try {
    manifest = JSON.parse(gunzipSync(compressed,
      {maxOutputLength: MAX_ARCHIVE_RAW_BYTES}).toString("utf8"));
  } catch {
    throw new Error("INVALID_RECORDED_DEPTH_ARCHIVE");
  }
  assert(manifest?.schema === RECORDED_DEPTH_SCHEMA && manifest.format === 1 &&
    manifest.source === SOURCE && isRecord(manifest.run) &&
    GIT_SHA.test(manifest.run.snapshotGeneration ?? "") &&
    ["complete", "partial", "stale", "unavailable"].includes(manifest.run.snapshotStatus) &&
    Number.isSafeInteger(manifest.run.now) && manifest.run.now >= 0 &&
    Array.isArray(manifest.observations), "INVALID_RECORDED_DEPTH_MANIFEST");
  archiveNames.set(manifest, expectedName);
  return manifest;
}

export function replayRecordedDepth(manifest, state) {
  assert(manifest?.schema === RECORDED_DEPTH_SCHEMA && manifest.format === 1 &&
    manifest.source === SOURCE && isRecord(manifest.run) &&
    Array.isArray(manifest.observations), "INVALID_RECORDED_DEPTH_MANIFEST");
  assert(Array.isArray(manifest.run.events), "MISSING_RECORDED_DISCOVERY_EVENTS");
  if (state === undefined) {
    assert(isRecord(manifest.checkpoint) && manifest.previousArchive === null,
      "INITIAL_REPLAY_CHECKPOINT_REQUIRED");
    state = manifest.checkpoint;
  } else {
    assert(manifest.checkpoint === null && typeof manifest.previousArchive === "string" &&
      manifest.previousArchive === state.recordedArchive, "RECORDED_ARCHIVE_SEQUENCE_MISMATCH");
  }
  const quotes = [];
  const seen = new Set();
  for (const row of manifest.observations) {
    assert(isRecord(row) && EVENT_ID.test(row.eventId ?? "") &&
      row.event?.eventId === row.eventId && row.source === SOURCE &&
      ["usable", "unavailable", "unusable"].includes(row.status) && !seen.has(row.eventId),
    "INVALID_RECORDED_DEPTH_OBSERVATION");
    seen.add(row.eventId);

    quotes.push(quoteFromObservation(row));
  }
  const snapshot = {
    generation: manifest.run.snapshotGeneration,
    observedAt: manifest.run.snapshotObservedAt,
    readAt: manifest.run.snapshotReadAt,
    status: manifest.run.snapshotStatus,
    reason: manifest.run.snapshotReason,
    events: manifest.run.events
  };
  const result = advanceForwardPaper({state, snapshot, quotes, now: manifest.run.now,
    recordedQuoteIds: manifest.observations.map(row => row.quoteId ?? null)});
  const name = archiveNames.get(manifest);
  assert(typeof name === "string", "DECODED_OR_ENCODED_REPLAY_ARCHIVE_REQUIRED");
  result.state.recordedArchive = name;
  return result;
}
