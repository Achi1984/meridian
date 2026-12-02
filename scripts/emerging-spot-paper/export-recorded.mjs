import {execFileSync, spawn} from "node:child_process";
import {createHash} from "node:crypto";
import {lstat, mkdir, open, readFile, realpath, rename, rmdir, unlink, writeFile} from "node:fs/promises";
import path from "node:path";
import {createInterface} from "node:readline";
import {pathToFileURL} from "node:url";
import {isDeepStrictEqual} from "node:util";
import {gzipSync} from "node:zlib";
import {decodeRecordedDepthArchive, replayRecordedDepth} from "./recorded-replay.mjs";
import {validateSnapshotPair} from "./recorded.mjs";

const REPORT = "emerging-spot-paper.json";
const STATE = "emerging-spot-paper-state.json";
const DISCOVERY = "spot-discovery.json";
const SHA = /^[a-f0-9]{40}$/;
const DEPTH = /^emerging-spot-paper-depth-[a-f0-9]{64}\.json\.gz$/;
const MAX_FILE = 8_000_000;
const MAX_REPLAY_STATE = 64_000_000;
const env = {...process.env, GIT_OPTIONAL_LOCKS: "0", GIT_NO_REPLACE_OBJECTS: "1",
  GIT_NO_LAZY_FETCH: "1", GIT_TERMINAL_PROMPT: "0"};
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
const within = (child, parent) => child === parent || child.startsWith(parent + path.sep);
const milliseconds = value => {
  const parsed = typeof value === "string" ? Date.parse(value) : value;
  return Number.isSafeInteger(parsed) && parsed >= 0 ? parsed : null;
};

function git(repo, ...args) {
  return execFileSync("git", [...gitLocation(repo), ...args],
    {env, maxBuffer: MAX_FILE + 1024, stdio: ["ignore", "pipe", "pipe"]});
}

const gitLocation = repo => repo.bare ? ["--git-dir", repo.path] : ["-C", repo.path];

function blob(repo, commit, file) {
  const spec = `${commit}:${file}`;
  let sha;
  try {
    sha = git(repo, "rev-parse", "--verify", spec).toString().trim();
  } catch {
    throw new Error(`MISSING_EVIDENCE: ${file} at ${commit}`);
  }
  if (!SHA.test(sha)) throw new Error(`INVALID_BLOB: ${spec}`);
  const size = Number(git(repo, "cat-file", "-s", sha).toString());
  if (!Number.isSafeInteger(size) || size > MAX_FILE) throw new Error(`OVERSIZED_BLOB: ${spec}`);
  return {sha, bytes: git(repo, "cat-file", "blob", sha)};
}

function committedAt(repo, sha) {
  const seconds = Number(git(repo, "show", "-s", "--format=%ct", sha).toString().trim());
  if (!Number.isSafeInteger(seconds) || seconds < 0) throw new Error(`INVALID_COMMIT_TIME: ${sha}`);
  return new Date(seconds * 1000).toISOString();
}

async function indexPublications(repo, revision, indexPath) {
  await unlink(indexPath).catch(error => { if (error.code !== "ENOENT") throw error; });
  const index = await open(indexPath, "wx");
  const child = spawn("git", [...gitLocation(repo), "log", "--first-parent",
    "--format=%H", "--diff-filter=AM", revision, "--", REPORT], {env, stdio: ["ignore", "pipe", "pipe"]});
  let stderr = "";
  child.stderr.setEncoding("utf8");
  child.stderr.on("data", chunk => { stderr = (stderr + chunk).slice(-4096); });
  const finished = new Promise((resolve, reject) => {
    child.on("error", reject);
    child.on("close", code => code === 0 ? resolve() : reject(new Error(`GIT_LOG_FAILED: ${stderr}`)));
  });
  try {
    for await (const line of createInterface({input: child.stdout, crlfDelay: Infinity})) {
      if (!SHA.test(line)) throw new Error("INVALID_GIT_LOG");
      await index.writeFile(line + "\n");
    }
    await finished;
  } finally {
    if (child.exitCode === null) child.kill();
    await finished.catch(() => {});
    await index.close();
  }
}

async function* publications(indexPath) {
  const index = await open(indexPath, "r");
  try {
    let remaining = (await index.stat()).size;
    if (remaining % 41 !== 0) throw new Error("INVALID_PUBLICATION_INDEX");
    while (remaining > 0) {
      const length = Math.min(remaining, 41 * 256);
      remaining -= length;
      const buffer = Buffer.alloc(length);
      const {bytesRead} = await index.read(buffer, 0, length, remaining);
      if (bytesRead !== length) throw new Error("INVALID_PUBLICATION_INDEX");
      const lines = buffer.toString("ascii").trimEnd().split("\n").reverse();
      for (const line of lines) {
        if (!SHA.test(line)) throw new Error("INVALID_PUBLICATION_INDEX");
        yield line;
      }
    }
  } finally { await index.close(); }
}

function publication(repo, commit) {
  const paperBlob = blob(repo, commit, REPORT);
  const paper = JSON.parse(paperBlob.bytes);
  if (paper.schema !== "EMERGING_SPOT_PAPER_FORWARD_V2") return null;
  if (!SHA.test(paper.source?.generation ?? "") ||
      paper.lastSnapshotGeneration !== paper.source.generation ||
      !Number.isSafeInteger(paper.generatedAt)) {
    throw new Error(`INVALID_PAPER_PUBLICATION: ${commit}`);
  }
  return {commit, paper, paperBlob};
}

function depthFor(repo, row) {
  const state = JSON.parse(blob(repo, row.commit, STATE).bytes);
  const name = state.depthArchives?.at(-1);
  if (!DEPTH.test(name ?? "")) throw new Error(`MISSING_NATIVE_DEPTH: ${row.commit} (${STATE} has no last archive)`);
  const data = blob(repo, row.commit, name);
  const archive = decodeRecordedDepthArchive(data.bytes, name);
  if (archive.run.snapshotGeneration !== row.paper.source.generation ||
      archive.run.now !== row.paper.generatedAt ||
      milliseconds(archive.run.snapshotObservedAt) !== milliseconds(row.paper.source.observedAt) ||
      archive.run.snapshotStatus !== row.paper.source.status) {
    throw new Error(`DEPTH_PUBLICATION_MISMATCH: ${row.commit} ${name}`);
  }
  return {name, data, archive};
}

function utc(value) {
  if (!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,3})?Z$/.test(value ?? "")) {
    throw new Error("START_AND_END_MUST_BE_EXPLICIT_UTC");
  }
  const time = Date.parse(value);
  if (!Number.isSafeInteger(time) || new Date(time).toISOString().slice(0, 19) !== value.slice(0, 19)) {
    throw new Error("INVALID_UTC_TIME");
  }
  return time;
}

async function atomicFile(dir, name, bytes) {
  const target = path.join(dir, name);
  try {
    const info = await lstat(target);
    if (!info.isFile() || info.size !== bytes.length) throw new Error(`OUTPUT_CONFLICT: ${name}`);
    const existing = await readFile(target);
    if (!existing.equals(bytes)) throw new Error(`OUTPUT_CONFLICT: ${name}`);
    return;
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
  }
  const part = target + ".part";
  await unlink(part).catch(error => { if (error.code !== "ENOENT") throw error; });
  await writeFile(part, bytes, {flag: "wx"});
  await rename(part, target);
}

function pin(commitSha, time, data, file) {
  return {commitSha, committedAt: time, blobSha: data.sha, sha256: digest(data.bytes), file};
}

export async function exportRecorded({repo, revision, start, end, output}) {
  const from = utc(start), to = utc(end);
  if (from > to) throw new Error("START_AFTER_END");
  const source = {path: await realpath(repo), bare: false};
  let bare;
  try {
    bare = git(source, "rev-parse", "--is-bare-repository").toString().trim();
  } catch {
    source.bare = true;
    bare = git(source, "rev-parse", "--is-bare-repository").toString().trim();
    if (bare !== "true") throw new Error("INVALID_GIT_REPOSITORY");
  }
  if (bare !== "true" && bare !== "false") throw new Error("INVALID_GIT_REPOSITORY");
  source.bare = bare === "true";
  const resolved = git(source, "rev-parse", "--verify", "--end-of-options", `${revision}^{commit}`).toString().trim();
  if (!SHA.test(resolved)) throw new Error("REVISION_MUST_RESOLVE_TO_SHA1_COMMIT");
  const worktree = bare === "false"
    ? await realpath(git(source, "rev-parse", "--show-toplevel").toString().trim())
    : null;
  const gitDir = await realpath(git(source, "rev-parse", "--absolute-git-dir").toString().trim());
  const commonDir = await realpath(path.resolve(source.path, git(source, "rev-parse", "--git-common-dir").toString().trim()));
  const parent = await realpath(path.dirname(path.resolve(output)));
  const dest = path.join(parent, path.basename(path.resolve(output)));
  if ([source.path, worktree, gitDir, commonDir].filter(Boolean)
    .some(dir => within(dest, dir) || within(dir, dest))) {
    throw new Error("OUTPUT_MUST_BE_OUTSIDE_SOURCE");
  }

  await mkdir(dest, {recursive: false}).catch(error => { if (error.code !== "EEXIST") throw error; });
  if (await realpath(dest) !== dest) throw new Error("OUTPUT_SYMLINK_NOT_ALLOWED");
  const lock = path.join(dest, ".export.lock");
  try { await mkdir(lock); } catch (error) {
    if (error.code === "EEXIST") throw new Error("EXPORT_LOCKED: another export is active or a stale .export.lock requires manual removal");
    throw error;
  }
  try {
  const marker = Buffer.from(JSON.stringify({schemaVersion: 1, revision: resolved, start, end}) + "\n");
  // A nonempty directory without our marker is never adopted.
  const {readdir} = await import("node:fs/promises");
  const names = await readdir(dest);
  if (!names.includes(".export.json") &&
      names.some(name => name !== ".export.lock" && name !== ".export.json.part")) {
    throw new Error("OUTPUT_DIRECTORY_NOT_EMPTY");
  }
  await atomicFile(dest, ".export.json", marker);

  const indexPath = path.join(dest, ".commits.jsonl.part");
  await indexPublications(source, resolved, indexPath);
  // Find the latest native checkpoint at or before the first requested publication.
  let checkpoint = null, first = null, previousArchive = null, previousPublication = null;
  for await (const commit of publications(indexPath)) {
    const row = publication(source, commit);
    if (!row || row.paper.generatedAt > to) continue;
    let depth;
    try { depth = depthFor(source, row); } catch (error) {
      if (row.paper.generatedAt >= from) throw error;
      continue;
    }
    if (depth.name === previousArchive) {
      if (!isDeepStrictEqual(previousPublication, row.paper)) throw new Error(`CONFLICTING_RETRY: ${commit}`);
      continue;
    }
    previousArchive = depth.name;
    previousPublication = row.paper;
    if (depth.archive.checkpoint && depth.archive.previousArchive === null) checkpoint = commit;
    if (row.paper.generatedAt >= from) { first = commit; break; }
  }
  if (!first) throw new Error("NO_PAPER_PUBLICATIONS_IN_REQUESTED_WINDOW");
  if (!checkpoint) throw new Error(`MISSING_INITIAL_CHECKPOINT: no native checkpoint at or before ${first}`);

  const entries = path.join(dest, ".snapshots.jsonl.part");
  await unlink(entries).catch(error => { if (error.code !== "ENOENT") throw error; });
  const stream = await open(entries, "wx");
  let active = false, previous = null, previousPaper = null;
  let replayState, priorTimes = null;
  let count = 0, actualFirst = null, actualLast = null;
  try {
    for await (const commit of publications(indexPath)) {
      if (commit === checkpoint) active = true;
      if (!active) continue;
      const row = publication(source, commit);
      if (!row) continue;
      if (row.paper.generatedAt > to) continue;
      const depth = depthFor(source, row);
      if (previous === depth.name) {
        if (!isDeepStrictEqual(previousPaper, row.paper)) throw new Error(`CONFLICTING_RETRY: ${commit}`);
        continue;
      }
      if (previous === null ? !(depth.archive.checkpoint && depth.archive.previousArchive === null) :
        depth.archive.previousArchive !== previous || depth.archive.checkpoint !== null) {
        throw new Error(`MISSING_DEPTH_PREFIX_OR_GAP: ${commit} expected ${previous}, found ${depth.archive.previousArchive}`);
      }
      const discoveryCommit = row.paper.source.generation;
      if (spawnAncestor(source, discoveryCommit, commit) === false) {
        throw new Error(`DISCOVERY_NOT_ANCESTOR: ${discoveryCommit} ${commit}`);
      }
      const discoveryBlob = blob(source, discoveryCommit, DISCOVERY);
      const discovery = JSON.parse(discoveryBlob.bytes);
      const observed = milliseconds(discovery.observedAt);
      const discoveryTime = committedAt(source, discoveryCommit);
      const paperTime = committedAt(source, commit);
      if (observed > Date.parse(discoveryTime) + 999 || Date.parse(discoveryTime) > Date.parse(paperTime) ||
          row.paper.generatedAt < observed || row.paper.generatedAt > Date.parse(paperTime) + 999) {
        throw new Error(`PUBLICATION_TIME_MISMATCH: ${commit}`);
      }
      const discoveryName = `discovery-${discoveryBlob.sha}.json.gz`;
      const paperName = `paper-${row.paperBlob.sha}.json.gz`;
      await atomicFile(dest, discoveryName, gzipSync(discoveryBlob.bytes));
      await atomicFile(dest, paperName, gzipSync(row.paperBlob.bytes));
      await atomicFile(dest, depth.name, depth.data.bytes);
      const entry = {
        discoveryPin: pin(discoveryCommit, discoveryTime, discoveryBlob, discoveryName),
        paperPin: pin(commit, paperTime, row.paperBlob, paperName),
        depthPin: pin(commit, paperTime, depth.data, depth.name)
      };
      try {
        priorTimes = validateSnapshotPair({...entry, discovery, paper: row.paper,
          nativeDepth: depth.archive}, priorTimes, {});
        replayState = replayRecordedDepth(depth.archive, replayState).state;
        if (Buffer.byteLength(JSON.stringify(replayState)) > MAX_REPLAY_STATE) {
          throw new Error("REPLAY_STATE_LIMIT_EXCEEDED");
        }
      } catch (error) {
        throw new Error(`REPLAY_INCOMPATIBLE: ${commit}: ${error.message}`);
      }
      await stream.writeFile(JSON.stringify(entry) + "\n");
      previous = depth.name;
      previousPaper = row.paper;
      actualFirst ??= {observedAt: observed, paperGeneratedAt: row.paper.generatedAt, commit};
      actualLast = {observedAt: observed, paperGeneratedAt: row.paper.generatedAt, commit};
      count++;
    }
  } finally { await stream.close(); }
  if (!count) throw new Error("NO_EXPORTABLE_PUBLICATIONS");
  // Assemble the potentially long manifest by streaming the on-disk index.
  const manifestPart = path.join(dest, "manifest.json.part");
  await unlink(manifestPart).catch(error => { if (error.code !== "ENOENT") throw error; });
  const manifest = await open(manifestPart, "wx");
  try {
    const metadata = {schemaVersion: 1, branch: "paper-dashboard-data", revision: resolved,
      requestedWindow: {start, end, basis: "paper.generatedAt", inclusive: true},
      actualWindow: {first: actualFirst, last: actualLast, snapshots: count},
      checkpointCommit: checkpoint,
      preCheckpointEvidence: "checkpoint_state_only_history_not_archived"};
    await manifest.writeFile(JSON.stringify(metadata).slice(0, -1) + ',"snapshots":[\n');
    const {createReadStream} = await import("node:fs");
    let separator = "";
    for await (const line of createInterface({input: createReadStream(entries), crlfDelay: Infinity})) {
      await manifest.writeFile(separator + line);
      separator = ",\n";
    }
    await manifest.writeFile("\n]}\n");
  } finally { await manifest.close(); }
  const manifestTarget = path.join(dest, "manifest.json");
  // Repeated exports are safe; only identical completed manifests may be reused.
  try {
    const {createHash: hash} = await import("node:crypto");
    const {createReadStream} = await import("node:fs");
    async function fileDigest(file) {
      const h = hash("sha256");
      for await (const chunk of createReadStream(file)) h.update(chunk);
      return h.digest("hex");
    }
    if (await fileDigest(manifestTarget) !== await fileDigest(manifestPart)) throw new Error("OUTPUT_CONFLICT: manifest.json");
    await unlink(manifestPart);
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    await rename(manifestPart, manifestTarget);
  }
  await unlink(entries);
  await unlink(indexPath);
  return {revision: resolved, checkpointCommit: checkpoint, actualWindow: {first: actualFirst, last: actualLast, snapshots: count}};
  } finally { await rmdir(lock); }
}

function spawnAncestor(repo, ancestor, commit) {
  try { git(repo, "merge-base", "--is-ancestor", ancestor, commit); return true; }
  catch (error) { if (error.status === 1) return false; throw error; }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const args = process.argv.slice(2);
    if (args.length !== 10 || args.some((value, i) => i % 2 === 0 &&
      !["--repo", "--revision", "--start", "--end", "--output"].includes(value))) {
      throw new Error("USAGE: node scripts/emerging-spot-paper/export-recorded.mjs --repo PATH --revision REV --start UTC --end UTC --output NEW_DIRECTORY");
    }
    const options = Object.fromEntries(Array.from({length: 5}, (_, i) => [args[2 * i].slice(2), args[2 * i + 1]]));
    if (Object.keys(options).length !== 5) throw new Error("DUPLICATE_OR_MISSING_OPTION");
    console.log(JSON.stringify(await exportRecorded(options), null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
