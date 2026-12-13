import test from 'node:test';
import assert from 'node:assert/strict';
import { V4, monthRange, simulateAsset, runV4 } from '../research/persistent-cross-venue-funding-spread-v4.js';

const HOUR = 3600000;
const T = k => { const [y, m] = k.split('-').map(Number); return Date.UTC(y, m - 1, 1); };

// Flat prices (basis 0). hlRate(monthKey) gives the hourly Hyperliquid rate; Binance pays 0.
function asset(months, hlRate, { price = 100, skip = [] } = {}) {
  const start = T(months[0]), end = T(monthRange(months.at(-1), months.at(-1))[0]) + 31 * 24 * HOUR;
  const key = t => { const d = new Date(t); return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}`; };
  const keep = t => !skip.includes(key(t)) && t < T(nextMonth(months.at(-1)));
  const bm = [], hm = [], bf = [], hf = [];
  for (let t = start; t < end; t += 8 * HOUR) if (keep(t)) { bm.push({ time: t, close: price }); hm.push({ t, c: String(price) }); bf.push({ fundingTime: t, fundingRate: 0 }); }
  for (let t = start; t < end; t += HOUR) if (keep(t)) hf.push({ time: t, fundingRate: String(hlRate(key(t))) });
  return { binanceMarks: bm, hyperliquidMarks: hm, binanceFunding: bf, hyperliquidFunding: hf };
}
function nextMonth(k) { let [y, m] = k.split('-').map(Number); m++; if (m === 13) { y++; m = 1; } return `${y}-${String(m).padStart(2, '0')}`; }

const ALL = monthRange('2024-09', '2025-03');       // data months
const STAGE = monthRange('2024-10', '2025-03');     // decision months

test('opens after a month >= 0.78 %, holds while positive, closes once, costs only twice', () => {
  // ~744 hourly settlements: 0.00002/h ≈ 1.49 %/month; then 0.000002/h ≈ 0.15 % (hold); then negative.
  const rate = k => (k <= '2024-11' ? 0.00002 : k <= '2025-01' ? 0.000002 : -0.00001);
  const r = simulateAsset('X', asset(ALL, rate), STAGE);
  // The signal lags one month: February is still held on January's positive reading.
  assert.deepEqual(r.monthly.map(m => m.active), [true, true, true, true, true, false]);
  assert.equal(r.trips.length, 1);
  assert.equal(r.trips[0].reason, 'DIFFERENTIAL_NOT_POSITIVE');
  assert.equal(r.costs, 2 * 2 * V4.notionalPerLeg * V4.bpsPerFill / 10000); // $32 per round trip
  assert.ok(Math.abs(r.trips[0].basis) < 1e-9);
  // Funding: short HL receives qH * rate * mark = 100 qty * rate * 100 per hour.
  assert.ok(r.funding > 0);
  assert.ok(Math.abs(r.net - (r.funding - 32)) < 1e-9);
});

test('a below-threshold month never opens', () => {
  const r = simulateAsset('X', asset(ALL, () => 0.000005), STAGE); // ≈ 0.37 %/month
  assert.equal(r.trips.length, 0);
  assert.equal(r.net, 0);
});

test('a failed data month closes an open position and blocks re-entry until a valid signal month', () => {
  const r = simulateAsset('X', asset(ALL, () => 0.00002, { skip: ['2024-12'] }), STAGE);
  assert.equal(r.trips[0].reason, 'DATA_FAIL_CLOSED');
  assert.deepEqual(r.monthly.map(m => m.active), [true, true, false, false, true, true]);
  assert.equal(r.trips.at(-1).reason, 'END_OF_STAGE');
  assert.deepEqual(r.failedMonths, ['2024-12']);
});

test('portfolio gate: exactly 75 % positive passes breadth, 2 of 3 fails it', () => {
  const good = asset(ALL, () => 0.00002);
  const bad = asset(ALL, k => (k === '2024-09' ? 0.00002 : k === '2024-10' ? -0.00005 : -0.00005));
  const four = runV4({ A: good, B: good, C: good, D: bad }, ['A', 'B', 'C', 'D'], STAGE);
  assert.equal(four.summary.activeAssetsPositiveShare, 0.75);
  assert.ok(!four.gate.reasons.includes('ACTIVE_ASSETS_POSITIVE_SHARE_LT_0.75'));
  const three = runV4({ A: good, B: good, D: bad }, ['A', 'B', 'D'], STAGE);
  assert.ok(three.gate.reasons.includes('ACTIVE_ASSETS_POSITIVE_SHARE_LT_0.75'));
  assert.equal(three.decision, 'V4_FAIL_RESEARCH_STOP');
});

test('amendment 1: millisecond jitter on Hyperliquid settlements does not fail the 2h gap rule', async () => {
  const { alignHyperliquidFunding } = await import('../research/persistent-cross-venue-funding-spread-v4.js');
  const rows = alignHyperliquidFunding([{ time: 1722470400097, fundingRate: '0' }, { time: 1722477600117, fundingRate: '0' }]);
  assert.equal(rows[1].time - rows[0].time, 2 * HOUR);
});
