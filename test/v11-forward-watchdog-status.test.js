import {test} from 'node:test';
import assert from 'node:assert/strict';
import {forwardTrackerStatus, watchdogStatus} from '../v11/paper-status.js';

const NOW = Date.UTC(2026, 11, 17, 6);

const fwd = {
  asOf: '2026-12-17T03:46:15+00:00', forwardStart: '2026-12-16',
  variants: {
    D2: {label: 'Donchian 20/10', closedTrades: 0, avgRealizedPct: 0,
         coins: {SOL: {closedTrades: 0, realizedPct: 0, open: {side: 'short'}}, BTC: {closedTrades: 0, realizedPct: 0, open: null}}},
    D3: {label: 'Donchian 40/15', closedTrades: 2, avgRealizedPct: -0.31, coins: {BTC: {open: null}}},
  },
};

test('forward tracker status', () => {
  const s = forwardTrackerStatus(fwd, NOW);
  assert.deepEqual(s.slice(0, 2), ['on', 'Aktiv']);
  assert.match(s[2], /^D2 \(Donchian 20\/10\): 0 abgeschl\. Trades/);
  assert.match(s[4][0], /offen: SOL Short$/);
  assert.match(s[4][1], /Ø realisiert −0,31 %/);
  assert.equal(forwardTrackerStatus(fwd, NOW + 4 * 86400000)[1], 'Stand veraltet');
  assert.equal(forwardTrackerStatus(null, NOW)[0], 'unknown');
  assert.equal(forwardTrackerStatus({...fwd, variants: {D2: {closedTrades: 'x'}}}, NOW)[0], 'unknown');
  assert.equal(forwardTrackerStatus({...fwd, variants: {D2: {...fwd.variants.D2, coins: null}}}, NOW)[0], 'unknown');
  assert.equal(forwardTrackerStatus({...fwd, variants: {D2: {...fwd.variants.D2, coins: {SOL: {open: true}}}}}, NOW)[0], 'unknown');
  assert.equal(forwardTrackerStatus({...fwd, variants: {D2: {...fwd.variants.D2, avgRealizedPct: null}}}, NOW)[0], 'unknown');
  assert.equal(forwardTrackerStatus({...fwd, asOf: new Date(NOW + 120000).toISOString()}, NOW)[0], 'unknown');
});

test('watchdog status', () => {
  const ok = {asOf: '2026-12-17T04:10:00Z', ok: true, alarms: [], positions: [{}, {}, {}]};
  assert.deepEqual(watchdogStatus(ok, NOW).slice(0, 3), ['on', 'OK', 'Keine Alarme · 3 Positionen mit Stop']);
  assert.equal(watchdogStatus({...ok, positions: [{stop: 1}, {stop: null}, {stop: null}]}, NOW)[2],
    'Keine Alarme · 3 Positionen (1 mit Stop, 2 ohne · MT)');
  const bad = {...ok, ok: false, alarms: ['SOL Short ohne Stop']};
  const b = watchdogStatus(bad, NOW);
  assert.deepEqual(b.slice(0, 2), ['warn', 'Alarm']);
  assert.equal(b[4][0], 'SOL Short ohne Stop');
  assert.equal(watchdogStatus(ok, NOW + 3 * 86400000)[1], 'Stand veraltet');
  assert.equal(watchdogStatus({asOf: 'x', ok: true}, NOW)[0], 'unknown');
  assert.equal(watchdogStatus({...ok, alarms: 'SOL ohne Stop'}, NOW)[0], 'unknown');
  assert.equal(watchdogStatus({...ok, positions: undefined}, NOW)[0], 'unknown');
  assert.equal(watchdogStatus({...ok, asOf: Math.floor(NOW / 1000)}, NOW)[0], 'unknown');
  assert.equal(watchdogStatus({...ok, asOf: NOW - 3600000}, NOW)[1], 'OK');
});

import {okxDemoD2Status, mtForwardStatus, mtExecutionStatus} from '../v11/paper-status.js';

test('mt execution status', () => {
  const r = {asOf: '2026-12-17T04:10:00Z', ok: true, alarms: [], positions: [], mt: {rows: [
    {market: 'BTC', targetUsd: -682, actualUsd: -691}, {market: 'SOL', targetUsd: -640, actualUsd: 0},
    {market: 'EWY', targetUsd: -236, actualUsd: 0}]}};
  const s = mtExecutionStatus(r, NOW);
  assert.deepEqual(s.slice(0, 3), ['warn', 'Abweichung', '2/3 im Ziel · abweichend: SOL']);
  assert.equal(mtExecutionStatus({...r, mt: {rows: r.mt.rows.slice(0, 1)}}, NOW)[1], 'Im Ziel');
  assert.equal(mtExecutionStatus({...r, mt: undefined}, NOW)[0], 'unknown');
  assert.equal(mtExecutionStatus({...r, mt: {rows: [{market: 'BTC', targetUsd: 100, actualUsd: -400}]}}, NOW)[1], 'Abweichung');
});
import {todayModel, briefLine, colourSegments} from '../v11/meridian-today.js';

test('okx demo d2 status', () => {
  const r = {id: 'MERIDIAN-D2-OKX-DEMO', asOf: '2026-12-17T00:24:00Z', positions: [{coin: 'DOGE', pos: '-30723'}],
    actions: [{coin: 'DOGE', kind: 'entry', sent: true}], notes: ['DOGE: Signal Short'], errors: []};
  const s = okxDemoD2Status(r, NOW);
  assert.deepEqual(s.slice(0, 3), ['on', 'Aktiv', 'Heute: DOGE eröffnet · vor dem Lauf 1 offen: DOGE Short']);
  const fresh = okxDemoD2Status({...r, positions: [], actions: [
    {coin: 'XRP', kind: 'entry', sent: true, body: {side: 'sell'}}, {coin: 'SOL', kind: 'exit', sent: true}]}, NOW);
  assert.equal(fresh[2], 'Heute: XRP Short eröffnet, SOL geschlossen · vor dem Lauf keine Position');
  assert.equal(okxDemoD2Status({...r, actions: []}, NOW)[2], 'vor dem Lauf 1 offen: DOGE Short');
  assert.equal(okxDemoD2Status({...r, errors: ['DOGE: RateLimited']}, NOW)[1], 'Fehler');
  assert.equal(okxDemoD2Status({...r, actions: [{coin: 'BTC', kind: 'entry', error: 'x'}]}, NOW)[1], 'Fehler');
  assert.equal(okxDemoD2Status({...r, id: 'other'}, NOW)[0], 'unknown');
  assert.equal(okxDemoD2Status(r, NOW + 2 * 86400000)[1], 'Stand veraltet');
});

test('mt forward status', () => {
  const r = {id: 'MERIDIAN-MT-FORWARD', asOf: '2026-12-17T03:50:00Z', returnPct: -0.04, costsPct: 0.039, sharpe: null,
    days: 1, firstAllocation: '2026-12-16', decisionDate: '2027-06-16', weights: {XAU: -0.0861, CL: 0.017, EWY: 0.001}};
  const s = mtForwardStatus(r, NOW);
  assert.deepEqual(s.slice(0, 3), ['on', 'Aktiv', 'Rendite −0,04 % seit 16.12. · 1 Tag']);
  assert.equal(s[4][0], 'Gewichte: XAU −8,6 %, CL +1,7 %');
  assert.equal(mtForwardStatus({...r, returnPct: 'x'}, NOW)[0], 'unknown');
});

test('today model', () => {
  const ok = ['on', 'OK', 'Keine Alarme', 1, []];
  const m = todayModel([['Wächter', ok], ['OKX-Demo D2', ['on', 'Aktiv', 'x', 1, []]]]);
  assert.equal(m.tone, 'on'); assert.equal(m.headline, 'Alles planmäßig');
  const a = todayModel([['Wächter', ['warn', 'Alarm', '1 Alarm(e)', 1, ['SOL ohne Stop']]]]);
  assert.equal(a.headline, 'Wächter meldet Alarm'); assert.deepEqual(a.alarms, ['SOL ohne Stop']);
  assert.equal(todayModel([['Wächter', ['unknown', 'Unbekannt', 'x']]]).headline, 'Keine Laufdaten verfügbar');
  // Optional rows stay compact, but missing data must remain visible.
  const quiet = todayModel([['Wächter', ok], ['Forward D2/D3', ['on', 'Aktiv', 'D2 (Donchian 20/10): 0 abgeschl. Trades · Ø realisiert 0,00 %', 1, []]],
    ['MT-Demo', ['unknown', 'Noch keine Daten', 'x', null, []]]]);
  assert.deepEqual(quiet.rows.map(r => r.label), ['Wächter']); assert.equal(quiet.headline, 'Teilweise ohne Daten');
  assert.deepEqual(quiet.missing, ['MT-Demo']);
  assert.equal(todayModel([]).tone, 'unknown');
  assert.equal(todayModel([['D2',['off','Gestoppt','x']]]).headline, '1 inaktiv');
  assert.equal(todayModel([['D2',['warn','Prüfen','x']]]).headline, '1 Hinweis');
});

test('Heute card shortens detail lines and caps them at two', () => {
  assert.equal(briefLine('OKX-Demo: Short-Entries XRP und DOGE am 17.12. von OKX angenommen (sCode 0), Richtung wie cubrik.'),
    'OKX-Demo: Short-Entries XRP und DOGE am 17.12. von OKX angenommen');
  assert.equal(briefLine('Keine Alarme'), 'Keine Alarme');
  assert.ok(briefLine('x'.repeat(30) + ' ' + 'y'.repeat(80)).length <= 92);
  const m = todayModel([['Wächter', ['on', 'OK', 'Keine Alarme', Date.UTC(2026, 11, 17, 4, 12), ['a', 'b', 'c', 'd']]]]);
  assert.deepEqual(m.rows[0].lines, ['a', 'b']);
  assert.equal(m.rows[0].hidden, 2);
  assert.match(m.rows[0].stamp, /^Stand 17\.12\./);
});

test('read() shares one fetch per URL and falls back to the last good answer', async () => {
  const {read, clearReadCache} = await import('../v11/paper-status.js');
  clearReadCache();
  const realFetch = globalThis.fetch, realNow = Date.now;
  let calls = 0, fail = false, now = 1e12;
  Date.now = () => now;
  globalThis.fetch = async () => { calls++; return fail ? {ok: false} : {ok: true, json: async () => ({n: calls})}; };
  try {
    const [a, b] = await Promise.all([read('u', true), read('u', true)]);
    assert.deepEqual([a, b, calls], [{n: 1}, {n: 1}, 1]);
    now += 300000; fail = true;
    assert.deepEqual(await read('u', true), {n: 1});
    now += 1900000;
    await assert.rejects(read('u', true));
    fail = false;
    assert.deepEqual(await read('u', true), {n: 4}); // no good value cached -> retried at once
    assert.deepEqual(await read('u', false), {n: 5}); // raw and api are cached separately
    clearReadCache();
    assert.deepEqual(await read('u', true), {n: 6}); // manual refresh clears the cache
  } finally { globalThis.fetch = realFetch; Date.now = realNow; clearReadCache(); }
});

test('cubrik status shows the total with and without Full Risk', async () => {
  const {cubrikDemoStatus} = await import('../v11/paper-status.js');
  const now = Date.UTC(2026, 11, 17, 22);
  const st = cubrikDemoStatus({id: 'MERIDIAN-AURUM-CUBRIK-DEMO', account: 'demo', asOf: now - 1000, agents: [
    {key: 'full', name: 'Full Risk 10 % (Perp)', trades: 1, realizedUsd: 1853.71, openUsd: 0, status: 'pausiert'},
    {key: 'd2', name: 'D2 (6 Perps)', trades: 0, realizedUsd: 0, openUsd: -746, status: 'aktiv'}]}, now);
  assert.match(st[4][0], /^Alle Agents gesamt \+1.?108 USD · ohne Full Risk [−-]746 USD \(Full Risk: 1 Trade\)$/);
});

test('Heute card colours signed amounts only', () => {
  const segs = colourSegments('Summe −817 USD · ohne Full Risk +1 037 USD · Rendite −0,87 % seit 16.12. · 3 Tage');
  assert.deepEqual(segs.filter(x => x.tone).map(x => [x.text.trim(), x.tone]),
    [['−817 USD', 'neg'], ['+1 037 USD', 'pos'], ['−0,87 %', 'neg']]);
  assert.equal(colourSegments('Stand 18.12., 05:09').filter(x => x.tone).length, 0);
  assert.equal(colourSegments('8/9 im Ziel').filter(x => x.tone).length, 0);
});

test('listing-short forward status', async () => {
  const {listingForwardStatus} = await import('../v11/paper-status.js');
  const now = Date.UTC(2026, 11, 19, 4);
  const empty = listingForwardStatus({id: 'MERIDIAN-LISTING-SHORT-FORWARD', asOf: '2026-12-19T03:50:00Z', start: '2026-12-18',
    trades: [], summary: {listings: 0, closed: 0, open: 0, stopped: 0, realizedPctAccount: 0, openPctAccount: 0}}, now);
  assert.equal(empty[0], 'on');
  assert.equal(empty[2], 'seit 18.12. noch kein neues Listing');
  const st = listingForwardStatus({id: 'MERIDIAN-LISTING-SHORT-FORWARD', asOf: '2026-12-19T03:50:00Z', start: '2026-12-18',
    trades: [{symbol: 'NEWUSDT', status: 'open', day: 5, netPctAccount: 0.12}],
    summary: {listings: 2, closed: 1, open: 1, stopped: 1, winRate: 0, pf: 0, realizedPctAccount: -0.6, openPctAccount: 0.12}}, now);
  assert.match(st[2], /^2 Listings · 1 abgeschlossen · realisiert −0,60 % · offen \+0,12 %$/);
  assert.match(st[4][0], /^Offen: NEW Tag 5 \+0,12 %$/);
  assert.equal(listingForwardStatus(null, now)[0], 'unknown');
  const stale = listingForwardStatus({id: 'MERIDIAN-LISTING-SHORT-FORWARD', asOf: '2026-12-10T03:50:00Z', start: '2026-12-18', trades: [],
    summary: {listings: 1, closed: 1, open: 0, stopped: 0, winRate: 100, pf: null, realizedPctAccount: 0.4, fundingPending: 1}}, now);
  assert.equal(stale[0], 'warn');
  assert.match(stale[4][0], /vorläufig, Funding für 1 ausstehend$/);
});

test('cubrik ledger older than 36 h is shown as stale', async () => {
  const {cubrikDemoStatus} = await import('../v11/paper-status.js');
  const now = Date.UTC(2026, 11, 18, 12);
  const ledger = asOf => ({id: 'MERIDIAN-AURUM-CUBRIK-DEMO', account: 'demo', asOf, agents: [
    {key: 'd2', name: 'D2', trades: 0, realizedUsd: 0, openUsd: -348, status: 'aktiv'}]});
  assert.equal(cubrikDemoStatus(ledger(now - 30 * 3600000), now)[0], 'on');
  assert.deepEqual(cubrikDemoStatus(ledger(now - 40 * 3600000), now).slice(0, 2), ['warn', 'Stand veraltet']);
});

test('watchdog shows net crypto exposure; ledger shows distance from the best day', async () => {
  const {watchdogStatus, cubrikDemoStatus} = await import('../v11/paper-status.js');
  const now = Date.UTC(2026, 11, 19, 6);
  const w = watchdogStatus({asOf: '2026-12-19T04:09:00Z', ok: true, alarms: [], notes: ['Hinweis'], positions: [],
    exposure: {cryptoNetUsd: -14250, cryptoNetPctEquity: -14.1, byAgent: {D2: -12900, MT: -1350}}}, now);
  assert.match(w[4][0], /^Krypto netto −14.250 USD \(−14,10 % vom Konto\) · D2 −12.900 USD · MT −1.350 USD$/);
  assert.equal(w[4][1], 'Hinweis');
  const c = cubrikDemoStatus({id: 'MERIDIAN-AURUM-CUBRIK-DEMO', account: 'demo', asOf: now - 3600000,
    agents: [{key: 'mt-multi-asset', name: 'MT', trades: 0, realizedUsd: -32, openUsd: -42, status: 'aktiv'}],
    history: [{date: '2026-12-18', agents: {'mt-multi-asset': 48}}, {date: '2026-12-19', agents: {'mt-multi-asset': -74}}]}, now);
  assert.ok(c[4].some(l => /^Verlauf seit 18\.12\.: MT −122 USD vom Hoch \(18\.12\.\)$/.test(l)), c[4].join(' | '));
});

test('Today shows the deviating market before routine checks and keeps the original report intact',()=>{
  const lines=['BTC: Ziel 700 USD','ETH: Ziel 800 USD','SOL: Ziel 500 USD · Ist 0 USD ⚠'];
  const model=todayModel([['D2',['on','OK','x']],['MT-Demo',['warn','Abweichung','SOL',null,lines]]]);
  assert.equal(model.rows[0].label,'MT-Demo');
  assert.match(model.rows[0].lines[0],/^SOL/);
  assert.equal(model.rows[0].hidden,1);
  assert.match(lines[0],/^BTC/);
});
