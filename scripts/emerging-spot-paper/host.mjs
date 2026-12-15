import {execFile as execFileCallback} from "node:child_process";
import {createHash} from "node:crypto";
import {promisify} from "node:util";
import {fileURLToPath, pathToFileURL} from "node:url";
import {gunzipSync, gzipSync} from "node:zlib";
import {advanceForwardPaper, createForwardState, prepareForwardState} from "./forward.mjs";
import {encodeRecordedDepthArchive} from "./recorded-replay.mjs";

const API = "https://api.github.com";
const BRANCH = "paper-dashboard-data";
const REPORT_PATH = "spot-discovery.json";
const STATE_PATHS = ["spot-discovery-state.json.gz", "spot-discovery-state.json"];
const ARCHIVE_PREFIX = "spot-discovery-events-";
const PAPER_STATE_PATH = "emerging-spot-paper-state.json";
const PAPER_REPORT_PATH = "emerging-spot-paper.json";
const MAX_FILE_BYTES = 64_000_000;
const MAX_HISTORY_BYTES = 256_000_000;
const MAX_PAPER_BYTES = 8 * 1024 * 1024;
const MAX_LEDGER_TOTAL_BYTES = 256_000_000;
const MAX_LEDGER_TOTAL_RAW_BYTES = 128_000_000;
const MAX_LEDGER_ARCHIVES = 8192;
const LEDGER_CHUNK_BYTES = 512 * 1024;
const MAX_DEPTH_ARCHIVES = 8192;
const MAX_DEPTH_TOTAL_BYTES = 128_000_000;
const MAX_DEPTH_TOTAL_RAW_BYTES = 128_000_000;
const MAX_GRAPHQL_BODY_BYTES = 12 * 1024 * 1024;
const GIT_SHA = /^[a-f0-9]{40}$/;
const LEDGER_PREFIX = "emerging-spot-paper-ledger-";
const LEDGER_SUFFIX = ".json.gz";
const DEPTH_PREFIX = "emerging-spot-paper-depth-";
const MAX_QUOTES_PER_RUN = 8;
const EXEC_FILE = promisify(execFileCallback);
const OKX_QUOTE_SCRIPT = fileURLToPath(new URL("../research/okx_eea_spot_depth.py", import.meta.url));

const jsonBytes = value => Buffer.from(JSON.stringify(value) + "\n", "utf8");
const validTime = value => typeof value === "string" && Number.isFinite(Date.parse(value));

async function requestJson(path, token, fetchImpl) {
  const response = await fetchImpl(`${API}/${path}`, {
    headers: {authorization: "Bearer " + token, accept: "application/vnd.github+json",
      "x-github-api-version": "2022-11-28"}
  });
  if (!response.ok) throw new Error(`GITHUB_API_${response.status}`);
  return response.json();
}

async function readBlob(repo, sha, token, fetchImpl) {
  if (!GIT_SHA.test(sha ?? "")) throw new Error("INVALID_DISCOVERY_BLOB_SHA");
  const blob = await requestJson(`repos/${repo}/git/blobs/${sha}`, token, fetchImpl);
  if (blob.sha !== sha || blob.encoding !== "base64" ||
      !Number.isSafeInteger(blob.size) || blob.size < 0 || blob.size > MAX_FILE_BYTES ||
      typeof blob.content !== "string") throw new Error("INVALID_DISCOVERY_BLOB");
  const expectedLength = 4 * Math.ceil(blob.size / 3);
  if (blob.content.length > expectedLength + Math.ceil(expectedLength / 60) * 2 + 2) {
    throw new Error("INVALID_DISCOVERY_BLOB_ENCODING");
  }
  const encodedParts = [];
  let part = "";
  for (let index = 0; index < blob.content.length; index++) {
    const code = blob.content.charCodeAt(index);
    if (code === 10 || code === 13) continue;
    if (code !== 43 && code !== 47 && !(code >= 48 && code <= 57) &&
        !(code >= 65 && code <= 90) && !(code >= 97 && code <= 122) && code !== 61) {
      throw new Error("INVALID_DISCOVERY_BLOB_ENCODING");
    }
    part += blob.content[index];
    if (part.length === 65536) {
      encodedParts.push(part);
      part = "";
    }
  }
  if (part) encodedParts.push(part);
  const encoded = encodedParts.join("");
  const padding = encoded.endsWith("==") ? 2 : encoded.endsWith("=") ? 1 : 0;
  if (encoded.length !== expectedLength || encoded.length % 4 !== 0 ||
      encoded.slice(0, -padding || undefined).includes("=") ||
      blob.size !== Math.floor(encoded.length / 4) * 3 - padding) {
    throw new Error("INVALID_DISCOVERY_BLOB_ENCODING");
  }
  const content = Buffer.from(encoded, "base64");
  const actual = createHash("sha1").update(`blob ${content.length}\0`).update(content).digest("hex");
  if (content.length !== blob.size || actual !== sha) throw new Error("DISCOVERY_BLOB_HASH_MISMATCH");
  return content;
}

function decodeJson(bytes, limit = MAX_FILE_BYTES) {
  if (bytes.length > limit) throw new Error("DISCOVERY_FILE_TOO_LARGE");
  return JSON.parse(bytes.toString("utf8"));
}

function decodeState(bytes, compressed) {
  let decoded = bytes;
  if (compressed) {
    decoded = gunzipSync(bytes, {maxOutputLength: MAX_FILE_BYTES});
  }
  const envelope = decodeJson(decoded);
  if (!compressed) return envelope;
  if (!envelope || envelope.format !== 1 || !envelope.state ||
      !Array.isArray(envelope.archives) || Object.hasOwn(envelope.state, "signals")) {
    throw new Error("INVALID_DISCOVERY_ENVELOPE");
  }
  return {state: envelope.state, archives: envelope.archives};
}

export async function readDiscoverySnapshot({repo, token, now = Date.now(), fetchImpl = fetch}) {
  const ref = await requestJson(`repos/${repo}/git/ref/heads/${BRANCH}`, token, fetchImpl);
  const generation = ref?.object?.sha;
  if (!GIT_SHA.test(generation ?? "")) throw new Error("INVALID_DISCOVERY_REF");
  const commit = await requestJson(`repos/${repo}/git/commits/${generation}`, token, fetchImpl);
  if (!GIT_SHA.test(commit?.tree?.sha ?? "")) throw new Error("INVALID_DISCOVERY_TREE_SHA");
  const tree = await requestJson(`repos/${repo}/git/trees/${commit.tree.sha}`, token, fetchImpl);
  if (tree.truncated !== false || !Array.isArray(tree.tree)) throw new Error("INCOMPLETE_DISCOVERY_TREE");
  const entries = new Map(tree.tree.filter(item =>
    item.path === REPORT_PATH || STATE_PATHS.includes(item.path) ||
    item.path?.startsWith(ARCHIVE_PREFIX)).map(item => [item.path, item]));
  for (const item of entries.values()) {
    if (item.type !== "blob" || item.mode !== "100644") throw new Error("INVALID_DISCOVERY_FILE");
  }
  const statePath = STATE_PATHS.find(path => entries.has(path));
  if (STATE_PATHS.filter(path => entries.has(path)).length > 1 ||
      !entries.has(REPORT_PATH) || !statePath) {
    return {generation, observedAt: null, readAt: now, status: "unavailable",
      reason: "missing_committed_discovery_snapshot", events: []};
  }
  const report = decodeJson(await readBlob(repo, entries.get(REPORT_PATH).sha, token, fetchImpl));
  const stateBytes = await readBlob(repo, entries.get(statePath).sha, token, fetchImpl);
  const decoded = decodeState(stateBytes, statePath.endsWith(".gz"));
  const sourceState = decoded.state ?? decoded;
  if (!report || report.schemaVersion !== 1 || !validTime(report.observedAt) ||
      sourceState.schemaVersion !== 1 || sourceState.updatedAt !== report.observedAt) {
    throw new Error("DISCOVERY_GENERATION_MISMATCH");
  }
  let events = Array.isArray(sourceState.signals) ? sourceState.signals : [];
  if (decoded.archives) {
    let decodedBytes = 0;
    events = [];
    for (const name of decoded.archives) {
      if (typeof name !== "string" ||
          !new RegExp(`^${ARCHIVE_PREFIX}[a-f0-9]{64}\\.json\\.gz$`).test(name)) {
        throw new Error("INVALID_DISCOVERY_ARCHIVE_REFERENCE");
      }
      const archive = entries.get(name);
      if (!archive) throw new Error("MISSING_DISCOVERY_ARCHIVE");
      const content = await readBlob(repo, archive.sha, token, fetchImpl);
      const expected = name.slice(ARCHIVE_PREFIX.length, -".json.gz".length);
      const actualHex = createHash("sha256").update(content).digest("hex");
      if (actualHex !== expected) throw new Error("DISCOVERY_ARCHIVE_HASH_MISMATCH");
      const rows = gunzipSync(content, {maxOutputLength: 16_000_000});
      decodedBytes += rows.length;
      if (decodedBytes > MAX_HISTORY_BYTES) throw new Error("DISCOVERY_HISTORY_TOO_LARGE");
      const chunk = decodeJson(rows, 16_000_000);
      if (!Array.isArray(chunk) || chunk.length < 1 || chunk.length > 2048) {
        throw new Error("INVALID_DISCOVERY_ARCHIVE");
      }
      events.push(...chunk);
    }
  } else if (!Array.isArray(sourceState.signals)) {
    throw new Error("INVALID_DISCOVERY_EVENT_HISTORY");
  }
  if (!Number.isSafeInteger(report.signalCount) || report.signalCount !== events.length) {
    throw new Error("DISCOVERY_EVENT_COUNT_MISMATCH");
  }
  const observedAt = Date.parse(report.observedAt);
  const age = now - observedAt;
  const status = report.coverage?.status === "complete" && age >= 0 && age <= 30 * 60_000
    ? "complete" : age < 0 || age > 30 * 60_000 ? "stale" : "partial";
  return {generation, observedAt: report.observedAt, readAt: now, status,
    reason: status === "complete" ? null : status === "stale" ? "discovery_snapshot_stale" :
      "discovery_snapshot_partial", events};
}

async function readPaperState(repo, generation, token, fetchImpl) {
  const commit = await requestJson(`repos/${repo}/git/commits/${generation}`, token, fetchImpl);
  if (!GIT_SHA.test(commit?.tree?.sha ?? "")) throw new Error("INVALID_PAPER_TREE_SHA");
  const tree = await requestJson(`repos/${repo}/git/trees/${commit.tree.sha}`, token, fetchImpl);
  if (tree.truncated !== false || !Array.isArray(tree.tree)) throw new Error("INCOMPLETE_PAPER_TREE");
  const ledgerEntries = tree.tree.filter(item => item.path?.startsWith(LEDGER_PREFIX));
  const entry = tree.tree.find(item => item.path === PAPER_STATE_PATH);
  if (!entry) {
    if (ledgerEntries.length || tree.tree.some(item =>
      item.path === PAPER_REPORT_PATH || item.path?.startsWith(DEPTH_PREFIX))) {
      throw new Error("PAPER_STATE_MISSING");
    }
    return {state: createForwardState(), tree: tree.tree};
  }
  if (entry.type !== "blob" || entry.mode !== "100644") throw new Error("INVALID_PAPER_STATE_FILE");
  return {state: prepareForwardState(decodeJson(await readBlob(repo, entry.sha, token, fetchImpl))),
    tree: tree.tree};
}

function archiveName(bytes) {
  return LEDGER_PREFIX + createHash("sha256").update(bytes).digest("hex") + LEDGER_SUFFIX;
}

async function loadPaperLedger(repo, state, tree, token, fetchImpl) {
  const refs = state.ledgerArchives ?? [];
  if (!Array.isArray(refs) || refs.length > MAX_LEDGER_ARCHIVES) {
    throw new Error("PAPER_LEDGER_INDEX_INVALID");
  }
  const entries = new Map(tree.filter(item => item.type === "blob" && item.mode === "100644")
    .map(item => [item.path, item]));
  const chunks = [];
  let totalBytes = 0;
  let totalRawBytes = 0;
  for (const name of refs) {
    if (typeof name !== "string" ||
        !new RegExp(`^${LEDGER_PREFIX}[a-f0-9]{64}\\.json\\.gz$`).test(name)) {
      throw new Error("PAPER_LEDGER_REFERENCE_INVALID");
    }
    const entry = entries.get(name);
    if (!entry) throw new Error("PAPER_LEDGER_ARCHIVE_MISSING");
    const compressed = await readBlob(repo, entry.sha, token, fetchImpl);
    if (archiveName(compressed) !== name) throw new Error("PAPER_LEDGER_ARCHIVE_HASH_MISMATCH");
    totalBytes += compressed.length;
    if (totalBytes > MAX_LEDGER_TOTAL_BYTES) throw new Error("PAPER_LEDGER_TOO_LARGE");
    const raw = gunzipSync(compressed, {maxOutputLength: LEDGER_CHUNK_BYTES});
    totalRawBytes += raw.length;
    if (totalRawBytes > MAX_LEDGER_TOTAL_RAW_BYTES) throw new Error("PAPER_LEDGER_TOO_LARGE");
    const archive = decodeJson(raw, LEDGER_CHUNK_BYTES);
    if (archive?.format !== 1 || !Array.isArray(archive.records)) {
      throw new Error("PAPER_LEDGER_ARCHIVE_INVALID");
    }
    chunks.push({name, records: archive.records, compressedBytes: compressed.length});
  }
  const detections = state.detections ?? {};
  for (const chunk of chunks) {
    for (const row of chunk.records) {
      if (row?.type === "detection" && row.record?.eventId) {
        if (detections[row.record.eventId]) throw new Error("PAPER_LEDGER_DUPLICATE_DETECTION");
        detections[row.record.eventId] = row.record;
      } else if (row?.type === "detection_state" && detections[row.eventId]) {
        Object.assign(detections[row.eventId], row.state);
      } else if (row?.type === "detection_state") {
        throw new Error("PAPER_LEDGER_UPDATE_WITHOUT_DETECTION");
      } else if (row?.type !== "journal") {
        throw new Error("PAPER_LEDGER_RECORD_INVALID");
      }
    }
  }
  if (chunks.length &&
      (state.totalDetected !== Object.keys(detections).length ||
        state.paperOpenedCount !== Object.values(detections)
          .filter(record => record.status === "paper_opened").length)) {
    throw new Error("PAPER_LEDGER_COUNTER_MISMATCH");
  }
  state.detections = detections;
  return chunks;
}

function mutableDetection(record) {
  return Object.fromEntries(["status", "pending", "entryAt", "lastQuoteAt", "market",
    "marketStatus", "entry"].filter(key => Object.hasOwn(record, key)
      ).map(key => [key, record[key]]));
}

function encodeLedgerChunk(records) {
  const raw = Buffer.from(JSON.stringify({format: 1, records}));
  if (raw.length > LEDGER_CHUNK_BYTES) throw new Error("PAPER_LEDGER_CHUNK_TOO_LARGE");
  const compressed = gzipSync(raw, {level: 9});
  return {name: archiveName(compressed), compressed};
}

function chunkLedgerRows(rows) {
  const chunks = [];
  let current = [];
  let currentBytes = Buffer.byteLength('{"format":1,"records":[]}');
  for (const row of rows) {
    const rowBytes = Buffer.byteLength(JSON.stringify(row)) + (current.length ? 1 : 0);
    if (rowBytes + Buffer.byteLength('{"format":1,"records":[]}') > LEDGER_CHUNK_BYTES) {
      throw new Error("PAPER_LEDGER_RECORD_TOO_LARGE");
    }
    if (current.length && currentBytes + rowBytes > LEDGER_CHUNK_BYTES) {
      chunks.push(encodeLedgerChunk(current));
      current = [];
      currentBytes = Buffer.byteLength('{"format":1,"records":[]}');
    }
    current.push(row);
    currentBytes += rowBytes;
  }
  if (current.length) chunks.push(encodeLedgerChunk(current));
  return chunks;
}

function appendPaperLedger(state, existingChunks, rows) {
  const refs = [...(state.ledgerArchives ?? [])];
  const files = [];
  const deletions = [];
  let replacedBytes = 0;
  if (rows.length) {
    const combined = existingChunks.length
      ? [...existingChunks.at(-1).records, ...rows] : null;
    if (combined && Buffer.byteLength(JSON.stringify({format: 1, records: combined}))
        <= LEDGER_CHUNK_BYTES) {
      const last = encodeLedgerChunk(combined);
      if (last.name !== refs.at(-1)) deletions.push(refs.at(-1));
      refs[refs.length - 1] = last.name;
      files.push(last);
      replacedBytes = existingChunks.at(-1).compressedBytes;
    } else {
      const fresh = chunkLedgerRows(rows);
      refs.push(...fresh.map(chunk => chunk.name));
      files.push(...fresh);
    }
  }
  const referencedBytes = existingChunks.reduce((sum, chunk) => sum + chunk.compressedBytes, 0) -
    replacedBytes + files.reduce((sum, file) => sum + file.compressed.length, 0);
  if (refs.length > MAX_LEDGER_ARCHIVES ||
      referencedBytes > MAX_LEDGER_TOTAL_BYTES) {
    throw new Error("PAPER_LEDGER_CAPACITY_EXCEEDED");
  }
  state.ledgerArchives = refs;
  return {files, deletions};
}

const DEPTH_PAGE_LIMITS = {
  count: 256, compressedBytes: MAX_DEPTH_TOTAL_BYTES, rawBytes: MAX_DEPTH_TOTAL_RAW_BYTES
};

function appendDepthArchive(state, tree, archive, generation, limits = DEPTH_PAGE_LIMITS) {
  const refs = state.depthArchives ?? [];
  if (refs.length > MAX_DEPTH_ARCHIVES || new Set(refs).size !== refs.length ||
      (state.depthArchivePreviousGeneration != null && !GIT_SHA.test(state.depthArchivePreviousGeneration))) {
    throw new Error("PAPER_DEPTH_INDEX_INVALID");
  }
  for (const [field, maximum] of Object.entries(DEPTH_PAGE_LIMITS)) {
    if (!Number.isSafeInteger(limits[field]) || limits[field] < 1 || limits[field] > maximum) {
      throw new Error("PAPER_DEPTH_PAGE_LIMIT_INVALID");
    }
  }
  const entries = new Map(tree.filter(item => item.type === "blob" && item.mode === "100644")
    .map(item => [item.path, item]));
  let compressedBytes = 0;
  for (const name of refs) {
    if (typeof name !== "string" ||
        !new RegExp(`^${DEPTH_PREFIX}[a-f0-9]{64}\\.json\\.gz$`).test(name)) {
      throw new Error("PAPER_DEPTH_REFERENCE_INVALID");
    }
    const entry = entries.get(name);
    if (!entry || !Number.isSafeInteger(entry.size) || entry.size < 0) {
      throw new Error("PAPER_DEPTH_ARCHIVE_MISSING");
    }
    compressedBytes += entry.size;
  }
  const existing = entries.get(archive.name);
  if (existing && existing.size !== archive.compressed.length) throw new Error("PAPER_DEPTH_ARCHIVE_INVALID");
  if (refs.includes(archive.name)) return {files: [], deletions: []};
  if (archive.compressed.length > limits.compressedBytes || archive.rawBytes > limits.rawBytes) {
    throw new Error("PAPER_DEPTH_ARCHIVE_TOO_LARGE");
  }
  const rollover = refs.length >= limits.count ||
    compressedBytes + archive.compressed.length > limits.compressedBytes ||
    state.depthArchiveRawBytes + archive.rawBytes > limits.rawBytes;
  if (rollover) {
    // The parent commit still contains every file on this page and its previous-page pointer.
    state.depthArchivePreviousGeneration = generation;
    state.depthArchives = [];
    state.depthArchiveRawBytes = 0;
  }
  state.depthArchives = [...state.depthArchives, archive.name];
  state.depthArchiveRawBytes += archive.rawBytes;
  return {files: existing ? [] : [archive], deletions: rollover ? refs : []};
}

function ledgerDelta(before, after, journalStart) {
  const rows = [];
  for (const [eventId, record] of Object.entries(after.detections)) {
    const prior = before.get(eventId);
    if (!prior) {
      rows.push({type: "detection", record});
    } else {
      const currentState = mutableDetection(record);
      if (JSON.stringify(currentState) !== JSON.stringify(mutableDetection(prior))) {
        rows.push({type: "detection_state", eventId, state: currentState});
      }
    }
  }
  for (const row of after.journal.slice(journalStart)) rows.push({type: "journal", row});
  return rows;
}

async function publish(repo, expectedHead, state, report, archives, deletions, token, fetchImpl) {
  const mutation = `mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid}}}`;
  const additions = [
    {path: PAPER_STATE_PATH, contents: jsonBytes(state).toString("base64")},
    {path: PAPER_REPORT_PATH, contents: jsonBytes(report).toString("base64")},
    ...archives.map(archive => ({path: archive.name,
      contents: archive.compressed.toString("base64")}))
  ];
  const body = JSON.stringify({query: mutation, variables: {input: {
    branch: {repositoryNameWithOwner: repo, branchName: BRANCH},
    expectedHeadOid: expectedHead, message: {headline: "Update emerging spot paper shadow"},
    fileChanges: {additions, deletions: deletions.map(path => ({path}))}
  }}});
  if (Buffer.byteLength(body) > MAX_GRAPHQL_BODY_BYTES) {
    throw new Error("PAPER_GRAPHQL_PAYLOAD_TOO_LARGE");
  }
  const response = await fetchImpl(`${API}/graphql`, {
    method: "POST",
    headers: {authorization: "Bearer " + token, accept: "application/vnd.github+json",
      "content-type": "application/json"},
    body
  });
  if (!response.ok) throw new Error(`GITHUB_GRAPHQL_${response.status}`);
  const result = await response.json();
  if (result.errors?.length) throw new Error("PAPER_PUBLICATION_CONFLICT");
  const oid = result.data?.createCommitOnBranch?.commit?.oid;
  if (!GIT_SHA.test(oid ?? "")) throw new Error("INVALID_PAPER_COMMIT_RESPONSE");
  return oid;
}

export async function fetchOkxEeaQuote(canonicalAssetId) {
  try {
    const {stdout} = await EXEC_FILE("python3", [
      OKX_QUOTE_SCRIPT, "--canonical-asset-id", canonicalAssetId,
      "--quote-budget", "100", "--assumed-taker-fee-bps", "20"
    ], {timeout: 30_000, maxBuffer: 1_000_000});
    return JSON.parse(stdout);
  } catch (error) {
    try {
      return JSON.parse(error.stdout);
    } catch {
      return {status: "unavailable", reasonCode: "public_data_unavailable"};
    }
  }
}

function normalizeOkxQuote(observation) {
  if (!observation || typeof observation !== "object") {
    return {status: "unavailable", reasonCode: "public_data_unavailable"};
  }
  if (observation.status !== "active") {
    return {...observation, status: "unavailable",
      reasonCode: observation.reasonCode ?? observation.reason ?? "public_data_unavailable"};
  }
  const number = value => {
    const parsed = Number(value);
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  };
  const bids = Array.isArray(observation.bids)
    ? observation.bids.map(level => [number(level?.[0]), number(level?.[1])]) : null;
  const asks = Array.isArray(observation.asks)
    ? observation.asks.map(level => [number(level?.[0]), number(level?.[1])]) : null;
  if (!bids?.length || !asks?.length || bids.some(level => level.some(value => value === null)) ||
      asks.some(level => level.some(value => value === null))) {
    return {status: "unavailable", reasonCode: "missing_executable_depth",
      receivedAt: observation.receivedAt};
  }
  const tickSize = number(observation.tickSize);
  const stepSize = number(observation.stepSize);
  const minimumQuantity = number(observation.minimumQuantity);
  if (!tickSize || !stepSize || !minimumQuantity) {
    return {status: "unavailable", reasonCode: "instrument_identity_mismatch",
      receivedAt: observation.receivedAt};
  }
  return {...observation, tickSize, stepSize, minimumQuantity, bids, asks};
}

export async function runHost({repo = process.env.GITHUB_REPOSITORY,
  token = process.env.GH_TOKEN, now = Date.now(), fetchImpl = fetch,
  quoteProvider = fetchOkxEeaQuote, clock = Date.now, depthPageLimits = DEPTH_PAGE_LIMITS,
  allowEntries = true, scannerCreatedAt = process.env.PAPER_SCANNER_CREATED_AT || null} = {}) {
  if (typeof repo !== "string" || !/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo) ||
      typeof token !== "string" || !token || typeof clock !== "function") {
    throw new Error("PAPER_HOST_CONFIGURATION_REQUIRED");
  }
  let slot = null;
  if (scannerCreatedAt !== null) {
    const created = Date.parse(scannerCreatedAt);
    if (!Number.isSafeInteger(created) || created < 0 || created > now) {
      throw new Error("INVALID_SCANNER_CREATION_TIME");
    }
    slot = created - created % 300_000;
  }
  for (let attempt = 0; attempt < 4; attempt++) {
    const snapshot = await readDiscoverySnapshot({repo, token, now, fetchImpl});
    const stored = await readPaperState(repo, snapshot.generation, token, fetchImpl);
    const state = stored.state;
    if (!allowEntries && !Object.values(state.arms).some(arm => arm.positions.length)) {
      return {generation: snapshot.generation, skipped: "archived"};
    }
    if (slot !== null && Number.isSafeInteger(state.lastScannerSlot) && slot <= state.lastScannerSlot) {
      return {generation: snapshot.generation, skipped: "scanner_slot_already_processed"};
    }
    const ledgerChunks = await loadPaperLedger(repo, state, stored.tree, token, fetchImpl);
    const priorDetections = ledgerChunks.length
      ? new Map(Object.entries(state.detections)
        .map(([eventId, record]) => [eventId, structuredClone(record)]))
      : new Map();
    const journalStart = ledgerChunks.length ? state.journal.length : 0;
    const detectionRecords = new Map(Object.values(state.detections ?? {})
      .map(record => [record.eventId, record]));
    if (snapshot.status === "complete" || snapshot.status === "partial") {
      for (const event of snapshot.events) {
        if (!detectionRecords.has(event.eventId)) {
          detectionRecords.set(event.eventId, {eventId: event.eventId,
            metadata: event, status: "awaiting_quote"});
        }
      }
    }
    const recordsToQuote = [...detectionRecords.values()].filter(record =>
      (allowEntries && record.status === "awaiting_quote") ||
      Object.values(state.arms ?? {}).some(arm => arm.positions?.some(position =>
        position.eventId === record.eventId)));
    const held = new Set(Object.values(state.arms).flatMap(arm =>
      arm.positions.map(position => position.assetId)));
    const pending = new Set(recordsToQuote.map(record => record.metadata?.id)
      .filter(id => typeof id === "string" && !held.has(id)));
    const rotate = (ids, cursorKey, limit) => {
      const assets = [...ids];
      if (!assets.length) return [];
      const cursor = Number.isSafeInteger(state[cursorKey]) && state[cursorKey] >= 0
        ? state[cursorKey] % assets.length : 0;
      const count = Math.min(assets.length, limit);
      const selected = Array.from({length: count}, (_, i) => assets[(cursor + i) % assets.length]);
      state[cursorKey] = (cursor + count) % assets.length;
      return selected;
    };
    const selected = rotate(held, "heldQuoteCursor", MAX_QUOTES_PER_RUN - (pending.size ? 1 : 0));
    selected.push(...rotate(pending, "quoteCursor", MAX_QUOTES_PER_RUN - selected.length));
    const observedByAsset = new Map();
    for (const assetId of selected) {
      try {
        observedByAsset.set(assetId, normalizeOkxQuote(
          await quoteProvider(assetId, {now, quoteCurrency: "USDC"})));
      } catch {
        observedByAsset.set(assetId, {status: "unavailable",
          reasonCode: "public_data_unavailable"});
      }
    }
    const quotes = [];
    for (const record of recordsToQuote) {
      const assetId = record.metadata?.id;
      if (!observedByAsset.has(assetId)) continue;
      const observation = observedByAsset.get(assetId);
      if (!observation || typeof observation !== "object") continue;
      quotes.push({...observation, eventId: record.eventId,
        ...(observation.status === "unavailable" ? {
          reasonCode: observation.reasonCode ?? observation.reason ?? "public_data_unavailable",
          receivedAt: observation.receivedAt ?? now
        } : {})});
    }
    const quoteReadAt = Math.max(now, clock());
    const {state: next, report} = advanceForwardPaper({
      state, snapshot, quotes, now: quoteReadAt, allowEntries
    });
    const depthArchive = encodeRecordedDepthArchive({
      snapshot, now: quoteReadAt, priorState: state,
      observations: quotes.map(quote => ({
        event: detectionRecords.get(quote.eventId)?.metadata,
        quote
      }))
    });
    const {files: archives, deletions} = appendPaperLedger(next, ledgerChunks,
      ledgerDelta(priorDetections, next, journalStart));
    const depthPage = appendDepthArchive(next, stored.tree, depthArchive, snapshot.generation, depthPageLimits);
    if (slot !== null) next.lastScannerSlot = slot;
    next.detections = {};
    next.journal = [];
    for (const account of Object.values(next.arms)) account.closed = [];
    if (Buffer.byteLength(JSON.stringify(next)) > MAX_PAPER_BYTES) throw new Error("PAPER_STATE_TOO_LARGE");
    try {
      const oid = await publish(repo, snapshot.generation, next, report,
        [...archives, ...depthPage.files], [...deletions, ...depthPage.deletions], token, fetchImpl);
      return {generation: snapshot.generation, publishedGeneration: oid, report};
    } catch (error) {
      if (error.message !== "PAPER_PUBLICATION_CONFLICT" || attempt === 3) throw error;
    }
  }
  throw new Error("PAPER_PUBLICATION_RETRIES_EXHAUSTED");
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const result = await runHost({allowEntries: false});
    console.log(JSON.stringify(result.report ?? result));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
