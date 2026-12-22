import test from 'node:test';
import assert from 'node:assert/strict';
import {solanaScout, solanaVeto, mountLiveScanner} from '../v11/solana-meme-report.js';

const now = 1796154120;
const c = {mint:'abc', asOf:now-120, quoteAt:now-15, liquidityUsd:5000, netResaleUsdc:19,
  holderTop10Pct:24, holderUpdatedAt:new Date(now*1000).toISOString(),
  ranks:{}, reasons:[], windows:{
    5:{observedMinutes:5, volumeUsd:51, changePct:1, uniqueBuyers:4},
    10:{observedMinutes:10, volumeUsd:100, uniqueBuyers:7},
    30:{observedMinutes:30, changePct:2}
  }};
const scan = {schema:1, asOf:c.asOf, warnings:[], sampled:1, qualified:0, candidates:[c]};

test('seven weighted criteria, no buyer independence inferred, independent veto despite maximum evidence', () => {
  const scout = solanaScout(c, now);
  assert.deepEqual(scout.checks.map(x => x[1]), [20,20,15,15,10,10,10]);
  assert.equal(scout.points, 55);
  assert.equal(scout.coverage, 55);
  assert.deepEqual(scout.checks.map(x => x[2]), [true,null,true,null,true,true,null]);
  assert.match(solanaVeto(scan, {...c, points:100, shortlistRank:1}, now).join(), /Tokenrechte/);
  assert.equal(solanaScout({...c, holderTop10Pct:25, netResaleUsdc:18.99}, now).points, 25);
  assert.equal(solanaScout({...c, windows:{...c.windows,10:{observedMinutes:10,volumeUsd:102}}}, now).points, 40);
});

test('legacy, incomplete, failed and stale input cannot unlock assessment', () => {
  const legacy = {...c, quoteAt:null, holderUpdatedAt:null, windows:{}};
  assert.equal(solanaScout(legacy, now).coverage, 0);
  assert.match(solanaVeto(scan, legacy, now).join(), /Halterdaten fehlen/);
  assert.match(solanaVeto(scan, c, now, true).join(), /Quelle/);
  assert.match(solanaVeto(scan, c, now+1800).join(), /veraltet/);
  assert.equal(solanaScout(c, now+301).coverage, 25);
});

test('mounted scanner displays Sentinel and flags a regressing update', async t => {
  let payload = scan;
  t.mock.method(Date,'now',() => now*1000);
  t.mock.method(globalThis,'setInterval',() => {});
  t.mock.method(globalThis,'fetch',async () => ({ok:true,json:async () => payload}));
  const doc = {hidden:false, createElement:element, addEventListener() {}};
  function element() {
    return {ownerDocument:doc, children:[], append(child) {this.children.push(child);},
      replaceChildren() {this.children = [];}, addEventListener() {}, setAttribute() {}};
  }
  const section = {...element(), open:true, querySelector:element};
  const text = el => [el.textContent,...el.children.map(text)].join(' ');
  const refresh = mountLiveScanner(section);
  await refresh();
  assert.match(text(section),/Meridian Sentinel/);
  assert.match(text(section),/55\/100 · Veto/);
  payload = {...scan, asOf:scan.asOf-60};
  await refresh();
  assert.match(text(section),/Aktualisierung fehlgeschlagen/);
  assert.match(text(section),/Quelle eingeschränkt/);
});
