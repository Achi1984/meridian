import {execFileSync, spawn} from "node:child_process";
import {createReadStream} from "node:fs";
import {createHash} from "node:crypto";
import {lstat, mkdtemp, open, opendir, readFile, realpath, rename, rm, unlink, writeFile} from "node:fs/promises";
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
  GIT_NO_LAZY_FETCH: "1", GIT_ALLOW_PROTOCOL: "", GIT_TERMINAL_PROMPT: "0"};
for (const key of ["GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE"]) delete env[key];
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
const within = (child, parent) => child === parent || child.startsWith(parent + path.sep);
const milliseconds = value => {
  const parsed = typeof value === "string" ? Date.parse(value) : value;
  return Number.isSafeInteger(parsed) && parsed >= 0 ? parsed : null;
};

const gitLocation = repo => repo.bare ? ["--git-dir", repo.path] : ["-C", repo.path];

function git(repo, ...args) {
  return execFileSync("git", [...gitLocation(repo), ...args], {env, stdio: ["ignore", "pipe", "pipe"], maxBuffer: MAX_FILE + 1024});
}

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
  try {
    source.bare = git(source, "rev-parse", "--is-bare-repository").toString().trim() === "true";
  } catch {
    // When safe.bareRepository=explicit, honor the explicitly supplied Git directory.
    source.bare = true;
    if (git(source, "rev-parse", "--is-bare-repository").toString().trim() !== "true") {
      throw new Error("INVALID_GIT_REPOSITORY");
    }
  }
  const resolved = git(source, "rev-parse", "--verify", "--end-of-options", `${revision}^{commit}`).toString().trim();
  if (!SHA.test(resolved)) throw new Error("REVISION_MUST_RESOLVE_TO_SHA1_COMMIT");
  const gitDir = await realpath(git(source, "rev-parse", "--absolute-git-dir").toString().trim());
  const commonDir = await realpath(path.resolve(source.path, git(source, "rev-parse", "--git-common-dir").toString().trim()));
  const parent = await realpath(path.dirname(path.resolve(output)));
  const target = path.join(parent, path.basename(path.resolve(output)));
  // Git can be invoked from a subdirectory, a linked checkout or its administrative
  // directory. Protect every registered worktree as well as the object store.
  const protectedRoots = [source.path, gitDir, commonDir];
  const worktrees = git(source, "worktree", "list", "--porcelain", "-z").toString().split("\0");
  for (const field of worktrees) {
    if (field.startsWith("worktree ")) {
      const root = field.slice("worktree ".length);
      protectedRoots.push(await realpath(root).catch(() => path.resolve(root)));
    }
  }
  if (protectedRoots.some(dir => within(target, dir) || within(dir, target))) {
    throw new Error("OUTPUT_MUST_BE_OUTSIDE_SOURCE");
  }
  const marker = Buffer.from(JSON.stringify({schemaVersion: 1, revision: resolved, start, end}) + "\n");
  async function checkTarget() {
    const info = await lstat(target).catch(error => {
      if (error.code !== "ENOENT") throw error;
      return null;
    });
    if (!info) return false;
    if (!info.isDirectory()) throw new Error("OUTPUT_SYMLINK_OR_NON_DIRECTORY");
    let any = false;
    let hasMarker = false;
    for await (const entry of await opendir(target)) {
      any = true;
      if (entry.name === ".export.lock") throw new Error("EXPORT_LOCKED");
      if (entry.name === ".export.json") hasMarker = true;
    }
    if (!any) return false;
    if (!hasMarker) throw new Error("OUTPUT_DIRECTORY_NOT_EMPTY");
    const markerFile = path.join(target, ".export.json");
    const metadata = await lstat(markerFile);
    if (!metadata.isFile() || metadata.size !== marker.length ||
        !(await readFile(markerFile)).equals(marker)) throw new Error("OUTPUT_CONFLICT: .export.json");
    return true;
  }
  await checkTarget();
  // Each writer has private staging. A killed writer can leave temporary files,
  // but cannot expose a partial bundle or block the next export.
  const dest = await mkdtemp(path.join(parent, ".recorded-export-"));
  try {
    await atomicFile(dest, ".export.json", marker);

    const indexPath = path.join(dest, ".commits.jsonl.part");
    await indexPublications(source, resolved, indexPath);
    // Find the latest native checkpoint at or before the first requested publication.
    let checkpoint = null, checkpointTime = null, first = null;
    const newestFirst = createReadStream(indexPath);
    try {
      for await (const commit of createInterface({input: newestFirst, crlfDelay: Infinity})) {
        const row = publication(source, commit);
        if (!row || row.paper.generatedAt > to) continue;
        if (checkpoint && row.paper.generatedAt < checkpointTime) {
          if (row.paper.generatedAt >= from) {
            throw new Error(`MISSING_NATIVE_DEPTH_PREFIX: requested publication ${commit} predates checkpoint ${checkpoint}`);
          }
          break;
        }
        if (!first && row.paper.generatedAt < from) break;
        const depth = depthFor(source, row);
        if (row.paper.generatedAt >= from) first = commit;
        if (depth.archive.checkpoint && depth.archive.previousArchive === null) {
          // A formatting-only republication can refer to the same checkpoint.
          // Pin it at the original commit that introduced its immutable archive.
          checkpoint = git(source, "log", "-1", "--first-parent", "--diff-filter=A",
            "--format=%H", commit, "--", depth.name).toString().trim();
          if (!SHA.test(checkpoint)) throw new Error(`MISSING_INITIAL_CHECKPOINT: ${commit}`);
          checkpointTime = row.paper.generatedAt;
          if (checkpointTime <= from) break;
        }
      }
    } finally { newestFirst.destroy(); }
    if (!first) throw new Error("NO_PAPER_PUBLICATIONS_IN_REQUESTED_WINDOW");
    if (!checkpoint) throw new Error(`MISSING_INITIAL_CHECKPOINT: no native checkpoint at or before ${first}`);

    const entries = path.join(dest, ".snapshots.jsonl.part");
    await unlink(entries).catch(error => { if (error.code !== "ENOENT") throw error; });
    const stream = await open(entries, "wx");
    let active = false, previous = null, previousPaper = null;
    let replayState, priorTimes = null;
    let count = 0, prefixSnapshots = 0, actualFirst = null, actualLast = null;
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
          const replayed = replayRecordedDepth(depth.archive, replayState);
          replayState = replayed.state;
          for (const key of ["source", "counts", "arms"]) {
            if (!isDeepStrictEqual(replayed.report[key], row.paper[key])) {
              throw new Error(`FORWARD_REPORT_MISMATCH: ${key}`);
            }
          }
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
        if (row.paper.generatedAt < from) prefixSnapshots++;
        count++;
      }
    } finally { await stream.close(); }
    if (!count || count === prefixSnapshots) throw new Error("NO_EXPORTABLE_PUBLICATIONS");
    // Assemble the potentially long manifest by streaming the on-disk index.
    const manifestPart = path.join(dest, "manifest.json.part");
    await unlink(manifestPart).catch(error => { if (error.code !== "ENOENT") throw error; });
    const manifest = await open(manifestPart, "wx");
    const actualWindow = {first: actualFirst, last: actualLast, snapshots: count,
      requestedSnapshots: count - prefixSnapshots, prefixSnapshots};
    try {
      const metadata = {schemaVersion: 1, branch: "paper-dashboard-data", revision: resolved,
        requestedWindow: {start, end, basis: "paper.generatedAt", inclusive: true},
        actualWindow,
        checkpointCommit: checkpoint,
        preCheckpointEvidence: "checkpoint_state_only_history_not_archived"};
      await manifest.writeFile(JSON.stringify(metadata).slice(0, -1) + ',"snapshots":[\n');

      let separator = "";
      for await (const line of createInterface({input: createReadStream(entries), crlfDelay: Infinity})) {
        await manifest.writeFile(separator + line);
        separator = ",\n";
      }
      await manifest.writeFile("\n]}\n");
    } finally { await manifest.close(); }
    if ((await lstat(manifestPart)).size > 64_000_000) throw new Error("RECORDED_MANIFEST_TOO_LARGE");
    await rename(manifestPart, path.join(dest, "manifest.json"));
    await unlink(entries);
    await unlink(indexPath);
    async function verifyExisting() {
      for await (const {name} of await opendir(dest)) {
        const file = path.join(target, name);
        const incoming = path.join(dest, name);
        const info = await lstat(file);
        if (!info.isFile() || info.size !== (await lstat(incoming)).size ||
            await fileDigest(file) !== await fileDigest(incoming)) {
          throw new Error(`OUTPUT_CONFLICT: ${name}`);
        }
      }
    }
    if (await checkTarget()) {
      await verifyExisting();
    } else {
      try { await rename(dest, target); }
      catch (error) {
        if (!["EEXIST", "ENOTEMPTY"].includes(error.code) || !(await checkTarget())) throw error;
        await verifyExisting();
      }
    }
    return {revision: resolved, checkpointCommit: checkpoint, actualWindow};
  } finally { await rm(dest, {recursive: true, force: true}); }
}

async function fileDigest(file) {
  const hash = createHash("sha256");
  for await (const chunk of createReadStream(file)) hash.update(chunk);
  return hash.digest("hex");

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
