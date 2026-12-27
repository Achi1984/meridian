import test from 'node:test';
import assert from 'node:assert/strict';
import { STATES, buildFixture, fixtureSet, describe } from './fixtures.mjs';

test('alle vier Zustände vorhanden', () => {
  assert.deepEqual(Object.keys(fixtureSet()), [...STATES]);
});

test('normal: Summen berechnet', () => {
  const d = describe(buildFixture('normal'));
  assert.equal(d.state, 'normal');
  assert.equal(d.banner, null);
  assert.ok(Math.abs(d.totalPnlDay - 32.8) < 1e-9);
});

test('stale: kein aktueller Gewinn, nur letzter bekannter Wert', () => {
  const d = describe(buildFixture('stale'));
  assert.equal(d.state, 'stale');
  assert.equal(d.totalPnlDay, null);
  assert.ok(d.accounts.every((a) => a.pnlDay === null && a.pnlTotal === null));
  assert.equal(d.accounts[0].lastKnownPnlDay, 42.1);
});

test('offline: alles null, nichts erfunden', () => {
  const d = describe(buildFixture('offline'));
  assert.equal(d.banner, 'Offline – keine Daten');
  assert.equal(d.totalPnlDay, null);
  for (const a of d.accounts) {
    assert.equal(a.equity, null);
    assert.equal(a.pnlDay, null);
    assert.equal(a.lastKnownPnlDay, null);
  }
});

test('missing: fehlende Werte bleiben null, keine Summe', () => {
  const f = buildFixture('missing');
  assert.equal(f.accounts[1].equity, null);
  const d = describe(f);
  assert.equal(d.state, 'missing');
  assert.equal(d.totalPnlDay, null);
  assert.equal(d.totalPnlTotal, null);
  assert.ok(d.accounts[0].incomplete && d.accounts[1].incomplete && !d.accounts[2].incomplete);
});

test('normal mit zu altem Zeitstempel gilt als veraltet; NaN wird null', () => {
  const f = buildFixture('normal');
  assert.equal(describe(f, { now: '2026-12-27T12:00:00Z' }).state, 'stale');
  f.accounts[0].pnlDay = NaN;
  assert.equal(describe(f).accounts[0].pnlDay, null);
  assert.equal(describe(f).totalPnlDay, null);
});

test('unbekannter Zustand wirft', () => {
  assert.throws(() => buildFixture('x'));
});
