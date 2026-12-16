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
