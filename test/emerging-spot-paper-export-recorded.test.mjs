import {test} from "node:test";
import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {mkdir, readFile, readdir, rm, writeFile} from "node:fs/promises";
import path from "node:path";
import {pathToFileURL} from "node:url";
import {createForwardState, advanceForwardPaper} from "../scripts/emerging-spot-paper/forward.mjs";
import {decodeRecordedDepthArchive, encodeRecordedDepthArchive} from "../scripts/emerging-spot-paper/recorded-replay.mjs";

test("offline Git export keeps a checkpoint prefix, skips retries and unrelated commits, and replays empty slots", async t => {
  const root = path.resolve(`.recorded-export-test-${process.pid}`);
  await mkdir(root);
  t.after(() => rm(root, {recursive: true, force: true}));
  const repo = path.join(root, "source");
  const output = path.join(root, "bundle");
  await mkdir(repo);
  const git = (...args) => execFileSync("git", ["-C", repo, ...args], {encoding: "utf8"}).trim();
  git("init", "-q");
  git("config", "user.name", "Fixture");
  git("config", "user.email", "fixture@example.invalid");
  const base = Date.parse("2026-01-01T00:00:00Z");
  function commit(message, at) {
    execFileSync("git", ["-C", repo, "add", "-A"]);
    execFileSync("git", ["-C", repo, "commit", "-qm", message], {
      env: {...process.env, GIT_AUTHOR_DATE: new Date(at).toISOString(),
        GIT_COMMITTER_DATE: new Date(at).toISOString()}
    });
    return git("rev-parse", "HEAD");
  }
  let state = createForwardState();
  let initialPublication;
  const depthNames = [];
  let rolloverPublication, rolloverGeneration;
  for (let index = 0; index < 3; index++) {
    const at = base + index * 300_000;
    const observed = at + (index === 0 ? 500 : 0);
    const discovery = {schemaVersion: 1, observedAt: new Date(observed).toISOString(),
      publicationSlotMs: at, coverage: {status: "partial"}, assets: [], signals: [], signalCount: 0};
    await writeFile(path.join(repo, "spot-discovery.json"), JSON.stringify(discovery));
    const generation = commit("discovery", index === 0 ? observed : at + 1000);
    const snapshot = {generation, observedAt: discovery.observedAt, readAt: at + 1500,
      status: "partial", events: []};
    const now = at + 2000;
    const archive = encodeRecordedDepthArchive({snapshot, now, priorState: state, observations: []});
    const result = advanceForwardPaper({state, snapshot, now, quotes: []});
    assert.equal(result.report.source.observedAt, observed);
    state = result.state;
    if (index === 2) {
      for (const name of state.depthArchives) await rm(path.join(repo, name));
      state.depthArchives = [archive.name];
      state.depthArchivePreviousGeneration = generation;
      rolloverGeneration = generation;
    } else {
      state.depthArchives.push(archive.name);
    }
    depthNames.push(archive.name);
    await writeFile(path.join(repo, archive.name), archive.compressed);
    await writeFile(path.join(repo, "emerging-spot-paper-state.json"), JSON.stringify(state));
    await writeFile(path.join(repo, "emerging-spot-paper.json"), JSON.stringify(result.report));
    const paperCommit = commit("paper publication", now);
    if (index === 0) initialPublication = paperCommit;
    if (index === 2) rolloverPublication = paperCommit;
    if (index <= 1) {
      await writeFile(path.join(repo, "emerging-spot-paper.json"), JSON.stringify(result.report, null, 2));
      commit("retry same publication", now + 100);
      await writeFile(path.join(repo, "unrelated.json"), JSON.stringify({index}));
      commit("unrelated", now + 200);
    }
  }
  const repeatedDiscovery = JSON.parse(await readFile(path.join(repo, "spot-discovery.json")));
  for (const [offset, status] of [[900_000, "partial"], [2_600_000, "stale"]]) {
    const now = base + offset;
    const snapshot = {generation: git("rev-parse", "HEAD"), observedAt: repeatedDiscovery.observedAt,
      readAt: now - 500, status, events: []};
    const archive = encodeRecordedDepthArchive({snapshot, now, priorState: state, observations: []});
    const result = advanceForwardPaper({state, snapshot, now, quotes: []});
    state = result.state;
    state.depthArchives.push(archive.name);
    depthNames.push(archive.name);
    await writeFile(path.join(repo, archive.name), archive.compressed);
    await writeFile(path.join(repo, "emerging-spot-paper-state.json"), JSON.stringify(state));
    await writeFile(path.join(repo, "emerging-spot-paper.json"), JSON.stringify(result.report));
    commit(`repeated ${status} paper`, now);
  }
  await rm(path.join(repo, "emerging-spot-paper.json"));
  commit("delete paper report", base + 2_610_000);
  await writeFile(path.join(repo, "emerging-spot-paper.json"), JSON.stringify({schema: "LEGACY"}));
  commit("legacy report", base + 2_611_000);
  const revision = git("rev-parse", "HEAD");
  const status = git("status", "--porcelain");
  const command = ["scripts/emerging-spot-paper/export-recorded.mjs", "--repo", repo,
    "--revision", "HEAD", "--start", new Date(base + 300_000).toISOString(),
    "--end", new Date(base + 2_700_000).toISOString(), "--output", output];
  const exported = JSON.parse(execFileSync(process.execPath, command, {encoding: "utf8"}));
  assert.equal(exported.revision, revision);
  assert.equal(exported.checkpointCommit, initialPublication);
  assert.equal(exported.actualWindow.snapshots, 5);
  assert.equal(exported.actualWindow.requestedSnapshots, 4);
  assert.equal(exported.actualWindow.prefixSnapshots, 1);
  assert.equal(exported.actualWindow.first.paperGeneratedAt, base + 2000);
  const manifest = JSON.parse(await readFile(path.join(output, "manifest.json")));
  assert.equal(manifest.snapshots[0].paperPin.commitSha, initialPublication);
  assert.deepEqual(manifest.snapshots.map(row => row.depthPin.file), depthNames);
  const priorPaper = manifest.snapshots[1].paperPin.commitSha;
  assert.deepEqual(await readFile(path.join(output, depthNames[1])),
    execFileSync("git", ["-C", repo, "show", `${priorPaper}:${depthNames[1]}`]));
  assert.throws(() => execFileSync("git", ["-C", repo, "cat-file", "-e",
    `${rolloverPublication}:${depthNames[1]}`], {stdio: "pipe"}));
  const rolloverState = JSON.parse(git("show", `${rolloverPublication}:emerging-spot-paper-state.json`));
  assert.deepEqual(rolloverState.depthArchives, [depthNames[2]]);
  assert.equal(rolloverState.depthArchivePreviousGeneration, rolloverGeneration);
  assert.equal(decodeRecordedDepthArchive(await readFile(path.join(output, depthNames[2])),
    depthNames[2]).previousArchive, depthNames[1]);
  assert.equal(manifest.snapshots[1].depthPin.commitSha, manifest.snapshots[1].paperPin.commitSha);
  const replay = JSON.parse(execFileSync(process.execPath,
    ["scripts/emerging-spot-paper/run.mjs", "--recorded", path.join(output, "manifest.json")],
    {encoding: "utf8"}));
  assert.equal(replay.window.snapshots, 5);
  assert.equal(replay.historicalEvidence.status, "recorded_window");
  assert.deepEqual(replay.coverage.map(row => row.depthObservationCount), [0, 0, 0, 0, 0]);
  assert.deepEqual(replay.coverage.map(row => row.observedAt),
    [base + 500, base + 300_000, base + 600_000, base + 600_000, base + 600_000]);
  assert.equal(replay.depthEvidence, "archived_without_usable_depth");
  await writeFile(path.join(output, "manifest.json.part"), "interrupted");
  await writeFile(path.join(output, ".snapshots.jsonl.part"), "interrupted");
  execFileSync(process.execPath, command);
  await mkdir(path.join(output, ".export.lock"));
  assert.throws(() => execFileSync(process.execPath, command, {stdio: "pipe"}), /EXPORT_LOCKED/);
  await rm(path.join(output, ".export.lock"), {recursive: true});
  const bare = path.join(root, "bare.git");
  execFileSync("git", ["init", "--bare", "--quiet", bare]);
  execFileSync("git", ["--git-dir", bare, "fetch", "--quiet", "--no-tags",
    "--no-write-fetch-head", repo, "+HEAD:refs/heads/fixture"]);
  execFileSync("git", ["--git-dir", bare, "symbolic-ref", "HEAD", "refs/heads/fixture"]);
  const bareCommand = command.slice();
  bareCommand[bareCommand.indexOf("--repo") + 1] = bare;
  bareCommand[bareCommand.indexOf("--output") + 1] = path.join(root, "bare-bundle");
  const bareResult = JSON.parse(execFileSync(process.execPath, bareCommand, {encoding: "utf8"}));
  assert.equal(bareResult.revision, revision);
  assert.equal(bareResult.actualWindow.snapshots, 5);
  const bareUnsafe = bareCommand.slice();
  bareUnsafe[bareUnsafe.indexOf("--output") + 1] = path.join(bare, "inside-bundle");
  assert.throws(() => execFileSync(process.execPath, bareUnsafe, {stdio: "pipe"}),
    /OUTPUT_MUST_BE_OUTSIDE_SOURCE/);
  const linked = path.join(root, "linked");
  git("worktree", "add", "--quiet", "--detach", linked, revision);
  const linkedCommand = command.slice();
  linkedCommand[linkedCommand.indexOf("--repo") + 1] = linked;
  linkedCommand[linkedCommand.indexOf("--output") + 1] = path.join(repo, ".git", "inside-bundle");
  assert.throws(() => execFileSync(process.execPath, linkedCommand, {stdio: "pipe"}),
    /OUTPUT_MUST_BE_OUTSIDE_SOURCE/);
  assert.equal(git("status", "--porcelain"), status);
  assert.equal(git("rev-parse", "HEAD"), revision);
  // A shallow reader has the paper files but cannot reconstruct the first native checkpoint.
  const shallow = path.join(root, "shallow");
  execFileSync("git", ["clone", "-q", "--depth=3", pathToFileURL(repo).href, shallow]);
  const shallowArgs = command.slice();
  shallowArgs[shallowArgs.indexOf("--repo") + 1] = shallow;
  shallowArgs[shallowArgs.indexOf("--start") + 1] = new Date(base + 2_600_000).toISOString();
  shallowArgs[shallowArgs.indexOf("--output") + 1] = path.join(root, "shallow-bundle");
  assert.throws(() => execFileSync(process.execPath, shallowArgs, {stdio: "pipe"}),
    /MISSING_INITIAL_CHECKPOINT|MISSING_DEPTH_PREFIX_OR_GAP/);
  await assert.rejects(readdir(path.join(root, "shallow-bundle")), {code: "ENOENT"});

  // Never claim a pre-existing, unrelated directory as an interrupted bundle.
  const occupied = path.join(root, "occupied");
  await mkdir(occupied);
  await writeFile(path.join(occupied, "keep.txt"), "keep");
  const occupiedArgs = command.slice();
  occupiedArgs[occupiedArgs.indexOf("--output") + 1] = occupied;
  assert.throws(() => execFileSync(process.execPath, occupiedArgs, {stdio: "pipe"}), /OUTPUT_DIRECTORY_NOT_EMPTY/);
  assert.deepEqual(await readdir(occupied), ["keep.txt"]);
  assert.equal(await readFile(path.join(occupied, "keep.txt"), "utf8"), "keep");

  const fork = path.join(root, "retry-source");
  git("worktree", "add", "-q", "--detach", fork, manifest.snapshots.at(-1).paperPin.commitSha);
  const retryReport = JSON.parse(await readFile(path.join(fork, "emerging-spot-paper.json")));
  retryReport.counts.detected += 1;
  await writeFile(path.join(fork, "emerging-spot-paper.json"), JSON.stringify(retryReport));
  execFileSync("git", ["-C", fork, "commit", "-qam", "conflicting retry"]);
  const retryArgs = command.slice();
  retryArgs[retryArgs.indexOf("--repo") + 1] = fork;
  retryArgs[retryArgs.indexOf("--output") + 1] = path.join(root, "conflicting-bundle");
  assert.throws(() => execFileSync(process.execPath, retryArgs, {stdio: "pipe"}), /CONFLICTING_RETRY/);
  await assert.rejects(readdir(path.join(root, "conflicting-bundle")), {code: "ENOENT"});

  const failed = command.slice();
  failed[failed.indexOf("--start") + 1] = "2026-01-01";
  assert.throws(() => execFileSync(process.execPath, failed, {stdio: "pipe"}), /START_AND_END_MUST_BE_EXPLICIT_UTC/);

  const at = base + 3_000_000;
  const discovery = {schemaVersion: 1, observedAt: new Date(at).toISOString(),
    publicationSlotMs: at, coverage: {status: "complete"}, assets: [], signals: [], signalCount: 0};
  await writeFile(path.join(repo, "spot-discovery.json"), JSON.stringify(discovery));
  const generation = commit("fresh discovery", at + 1000);
  const snapshot = {generation, observedAt: discovery.observedAt, readAt: at + 1500,
    status: "stale", events: []};
  const archive = encodeRecordedDepthArchive({snapshot, now: at + 2000, priorState: state, observations: []});
  const result = advanceForwardPaper({state, snapshot, now: at + 2000, quotes: []});
  state = result.state;
  state.depthArchives.push(archive.name);
  await writeFile(path.join(repo, archive.name), archive.compressed);
  await writeFile(path.join(repo, "emerging-spot-paper-state.json"), JSON.stringify(state));
  await writeFile(path.join(repo, "emerging-spot-paper.json"), JSON.stringify(result.report));
  commit("stale paper", at + 2000);
  const staleCommand = command.slice();
  staleCommand[staleCommand.indexOf("--output") + 1] = path.join(root, "stale-bundle");
  staleCommand[staleCommand.indexOf("--end") + 1] = new Date(at + 3000).toISOString();
  assert.throws(() => execFileSync(process.execPath, staleCommand, {stdio: "pipe"}),
    /RECORDED_COMMIT_TIME_MISMATCH/);
  state.depthArchives.push("emerging-spot-paper-depth-" + "a".repeat(64) + ".json.gz");
  result.report.generatedAt = at + 3000;
  await writeFile(path.join(repo, "emerging-spot-paper-state.json"), JSON.stringify(state));
  await writeFile(path.join(repo, "emerging-spot-paper.json"), JSON.stringify(result.report));
  commit("missing depth", at + 3000);
  const missingCommand = command.slice();
  missingCommand[missingCommand.indexOf("--output") + 1] = path.join(root, "missing-bundle");
  missingCommand[missingCommand.indexOf("--start") + 1] = new Date(at + 3000).toISOString();
  missingCommand[missingCommand.indexOf("--end") + 1] = new Date(at + 3000).toISOString();
  assert.throws(() => execFileSync(process.execPath, missingCommand, {stdio: "pipe"}), /MISSING_EVIDENCE: emerging-spot-paper-depth-/);
});

test("an exporter invoked from a subdirectory protects the whole source working tree", async t => {
  const root = path.resolve(`.recorded-export-path-test-${process.pid}`);
  await mkdir(root);
  t.after(() => rm(root, {recursive: true, force: true}));
  const main = path.join(root, "main");
  execFileSync("git", ["init", "-q", main]);
  execFileSync("git", ["-C", main, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
    "commit", "-qm", "root", "--allow-empty"]);
  const linked = path.join(root, "linked");
  execFileSync("git", ["-C", main, "worktree", "add", "-q", "--detach", linked, "HEAD"]);
  for (const worktree of [main, linked]) {
    const subdir = path.join(worktree, "nested");
    await mkdir(subdir);
    const original = await readdir(worktree);
    const target = path.join(worktree, "new-bundle");
    assert.throws(() => execFileSync(process.execPath,
      ["scripts/emerging-spot-paper/export-recorded.mjs", "--repo", subdir, "--revision", "HEAD",
       "--start", "2026-01-01T00:00:00Z", "--end", "2026-01-02T00:00:00Z", "--output", target],
      {stdio: "pipe"}), /OUTPUT_MUST_BE_OUTSIDE_SOURCE/);
    assert.deepEqual(await readdir(worktree), original);
  }
});
