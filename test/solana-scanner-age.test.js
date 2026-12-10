import test from 'node:test';
import assert from 'node:assert/strict';
import {mountLiveScanner} from '../v11/solana-meme-report.js';

test('closed scanner rejects future and millisecond timestamps and accepts the next valid scan', async t => {
  const now = 1796154120;
  let asOf, reads = 0, tick;
  t.mock.method(Date, 'now', () => now * 1000);
  t.mock.method(globalThis, 'setInterval', callback => { tick = callback; });
  t.mock.method(globalThis, 'fetch', async () => {
    reads++;
    return {ok: true, json: async () => ({schema: 1, asOf, sampled: 0, qualified: 0, warnings: [], candidates: []})};
  });
  const doc = {hidden: false, createElement: element, addEventListener() {}};
  function element() {
    return {ownerDocument: doc, children: [], append(child) { this.children.push(child); },
      addEventListener() {}, setAttribute(name, value) { this[name] = value; }};
  }
  const header = element();
  const section = {...element(), open: false, querySelector: () => header, getClientRects: () => [{}]};
  const refresh = mountLiveScanner(section);
  const badge = header.children[0];

  for (asOf of [now + 86400, now * 1000]) {
    await refresh();
    assert.equal(badge['data-paper-lamp'], 'warn');
    assert.equal(badge.textContent, 'Scan nicht verfügbar');
  }
  asOf = now - 10147 * 60;
  await refresh();
  assert.equal(badge.textContent, 'Scan vor 7 Tagen · veraltet');
  asOf = now - 90 * 60;
  await refresh();
  assert.equal(badge.textContent, 'Scan vor 90 Min. · veraltet');
  asOf = now + 86400;
  await refresh();
  assert.equal(badge.textContent, 'Scan vor 90 Min. · veraltet · Abruf fehlgeschlagen');
  asOf = now;
  await refresh();
  assert.equal(badge['data-paper-lamp'], 'on');
  assert.equal(badge.textContent, 'Scan gerade eben');
  tick();
  assert.equal(reads, 6);
});
