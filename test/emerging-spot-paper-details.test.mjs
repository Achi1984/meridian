import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {cp, mkdtemp, readFile, readdir, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const cli = fileURLToPath(new URL('../scripts/emerging-spot-paper/run.mjs', import.meta.url));
const fixture = fileURLToPath(new URL('../research/data/emerging-spot-recorded/', import.meta.url));

test('failed replay exports can be retried and completed details cannot be overwritten', async () => {
  const root = await mkdtemp(path.join(tmpdir(), 'meridian-details-'));
  try {
    const data = path.join(root, 'data');
    await cp(fixture, data, {recursive: true});
    const manifestPath = path.join(data, 'manifest.json');
    const original = await readFile(manifestPath, 'utf8');
    const manifest = JSON.parse(original);
    manifest.snapshots.at(-1).paperPin.sha256 = '0'.repeat(64);
    await writeFile(manifestPath, JSON.stringify(manifest));
    const details = path.join(root, 'slots.jsonl');
    const run = () => spawnSync(process.execPath, [cli, '--recorded', manifestPath,
      '--details-jsonl', details], {encoding: 'utf8'});

    const failed = run();
    assert.notEqual(failed.status, 0);
    assert.match(failed.stderr, /HASH_MISMATCH/);
    assert.deepEqual(await readdir(root), ['data']);

    await writeFile(manifestPath, original);
    assert.equal(run().status, 0);
    const complete = await readFile(details, 'utf8');
    assert.equal(complete.trimEnd().split('\n').length, manifest.snapshots.length);
    assert.notEqual(run().status, 0);
    assert.equal(await readFile(details, 'utf8'), complete);
  } finally {
    await rm(root, {recursive: true, force: true});
  }
});
