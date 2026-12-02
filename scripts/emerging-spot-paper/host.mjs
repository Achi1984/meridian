import {execFile as execFileCallback} from "node:child_process";
import {createHash} from "node:crypto";
import {promisify} from "node:util";
import {fileURLToPath, pathToFileURL} from "node:url";
import {gunzipSync} from "node:zlib";
import {advanceForwardPaper, createForwardState, prepareForwardState} from "./forward.mjs";

const API = "https://api.github.com";
const BRANCH = "paper-dashboard-data";
const REPORT_PATH = "spot-discovery.json";
const STATE_PATHS = ["spot-discovery-state.json.gz", "spot-discovery-state.json"];
const ARCHIVE_PREFIX = "spot-discovery-events-";
const PAPER_STATE_PATH = "emerging-spot-paper-state.json";
const PAPER_REPORT_PATH = "emerging-spot-paper.json";
const MAX_FILE_BYTES = 64_000_000;
const MAX_HISTORY_BYTES = 256_000_000;
const MAX_PAPER_BYTES = 16_000_000;
const GIT_SHA = /^[a-f0-9]{40}$/;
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
  const encoded = blob.content.replace(/\s/g, "");
  if (!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(encoded)) {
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
  const entry = tree.tree.find(item => item.path === PAPER_STATE_PATH);
  if (!entry) return createForwardState();
  if (entry.type !== "blob" || entry.mode !== "100644") throw new Error("INVALID_PAPER_STATE_FILE");
  return prepareForwardState(decodeJson(await readBlob(repo, entry.sha, token, fetchImpl)));
}

async function publish(repo, expectedHead, state, report, token, fetchImpl) {
  const mutation = `mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid}}}`;
  const additions = [
    {path: PAPER_STATE_PATH, contents: jsonBytes(state).toString("base64")},
    {path: PAPER_REPORT_PATH, contents: jsonBytes(report).toString("base64")}
  ];
  const response = await fetchImpl(`${API}/graphql`, {
    method: "POST",
    headers: {authorization: "Bearer " + token, accept: "application/vnd.github+json",
      "content-type": "application/json"},
    body: JSON.stringify({query: mutation, variables: {input: {
      branch: {repositoryNameWithOwner: repo, branchName: BRANCH},
      expectedHeadOid: expectedHead, message: {headline: "Update emerging spot paper shadow"},
      fileChanges: {additions}
    }}})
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
  quoteProvider = fetchOkxEeaQuote, clock = Date.now} = {}) {
  if (typeof repo !== "string" || !/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo) ||
      typeof token !== "string" || !token || typeof clock !== "function") {
    throw new Error("PAPER_HOST_CONFIGURATION_REQUIRED");
  }
  for (let attempt = 0; attempt < 4; attempt++) {
    const snapshot = await readDiscoverySnapshot({repo, token, now, fetchImpl});
    const state = await readPaperState(repo, snapshot.generation, token, fetchImpl);
    const detectionRecords = new Map(Object.values(state.detections ?? {})
      .map(record => [record.eventId, record]));
    if (snapshot.status === "complete") {
      for (const event of snapshot.events) {
        if (!detectionRecords.has(event.eventId)) {
          detectionRecords.set(event.eventId, {eventId: event.eventId,
            metadata: event, status: "awaiting_quote"});
        }
      }
    }
    const recordsToQuote = [...detectionRecords.values()].filter(record =>
      record.status === "awaiting_quote" ||
      Object.values(state.arms ?? {}).some(arm => arm.positions?.some(position =>
        position.eventId === record.eventId)));
    const needed = [...new Set(recordsToQuote
      .map(record => record.metadata?.id)
      .filter(id => typeof id === "string"))];
    const cursor = Number.isSafeInteger(state.quoteCursor) && state.quoteCursor >= 0
      ? state.quoteCursor : 0;
    const start = needed.length ? cursor % needed.length : 0;
    const selected = needed.length
      ? Array.from({length: Math.min(MAX_QUOTES_PER_RUN, needed.length)}, (_, index) =>
        needed[(start + index) % needed.length])
      : [];
    if (needed.length) state.quoteCursor = (start + selected.length) % needed.length;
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
        state, snapshot, quotes, now: quoteReadAt
    });
    if (Buffer.byteLength(JSON.stringify(next)) > MAX_PAPER_BYTES) throw new Error("PAPER_STATE_TOO_LARGE");
    try {
      const oid = await publish(repo, snapshot.generation, next, report, token, fetchImpl);
      return {generation: snapshot.generation, publishedGeneration: oid, report};
    } catch (error) {
      if (error.message !== "PAPER_PUBLICATION_CONFLICT" || attempt === 3) throw error;
    }
  }
  throw new Error("PAPER_PUBLICATION_RETRIES_EXHAUSTED");
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const result = await runHost();
    console.log(JSON.stringify(result.report));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
