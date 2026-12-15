import test from 'node:test';
import assert from 'node:assert/strict';
import { reduceOnlyTarget } from './wallet-paper-archive.mjs';

test('wallet archival targets allow only reductions through the original exit logic', () => {
  for (const sign of [-1, 1]) {
    assert.equal(reduceOnlyTarget(0, sign), 0);
    assert.equal(reduceOnlyTarget(sign, 2*sign), sign);
    assert.equal(reduceOnlyTarget(sign, 0.5*sign), 0.5*sign);
    assert.equal(reduceOnlyTarget(sign, -sign), 0);
    assert.equal(reduceOnlyTarget(sign, 0), 0);
  }
  assert.throws(() => reduceOnlyTarget(1, NaN));
});

test('retired flat wallet exits offline and repeated runs preserve the exact ledger', async () => {
  const { mkdtemp, writeFile, readFile, rm } = await import('node:fs/promises');
  const { tmpdir } = await import('node:os');
  const { join } = await import('node:path');
  const { fileURLToPath } = await import('node:url');
  const { execFileSync } = await import('node:child_process');
  const cwd = await mkdtemp(join(tmpdir(), 'wallet-archive-'));
  const entrypoint = fileURLToPath(new URL('./wallet-paper.mjs', import.meta.url));
  const file = join(cwd,'wallet-paper.json');
  try {
    const ledger = { phase:'running', copy:{ balance:998, positions:{} },
      confirmation:{ balance:1001, decisions:{past:{accepted:true,closed:true}} },
      events:[{key:'old'}], signals:[], gaps:7 };
    await writeFile(file, JSON.stringify(ledger));
    execFileSync(process.execPath, [entrypoint], {cwd, timeout:3000});
    const first = await readFile(file, 'utf8');
    const saved = JSON.parse(first);
    assert.equal(saved.phase, 'archived');
    assert.equal(saved.copy.valuation.equityBeforeExitFees, 998);
    assert.equal(saved.gaps, 7);
    assert.deepEqual(saved.events, ledger.events);
    assert.deepEqual(saved.confirmation, ledger.confirmation);
    execFileSync(process.execPath, [entrypoint], {cwd, timeout:3000});
    assert.equal(await readFile(file,'utf8'), first);
  } finally { await rm(cwd, {recursive:true,force:true}); }
});
