import test from 'node:test';
import assert from 'node:assert/strict';
import { completedDecisionMonths, dataWindow, evaluateStageB, STAGE_B } from '../research/v4-stage-b.js';
import { monthRange } from '../research/persistent-cross-venue-funding-spread-v4.js';

const HOUR = 3600000;
const T = k => { const [y, m] = k.split('-').map(Number); return Date.UTC(y, m - 1, 1); };
const next = k => { let [y, m] = k.split('-').map(Number); m++; if (m === 13) { y++; m = 1; } return `${y}-${String(m).padStart(2, '0')}`; };
function asset(first, last, hlRate, price = 100) {
  const start = T(first), end = T(next(last));
  const key = t => { const d = new Date(t); return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}`; };
  const bm = [], hm = [], bf = [], hf = [];
  for (let t = start; t < end; t += 8 * HOUR) { bm.push({ time: t, close: price }); hm.push({ t, c: String(price) }); bf.push({ fundingTime: t, fundingRate: 0 }); }
  for (let t = start; t < end; t += HOUR) hf.push({ time: t, fundingRate: String(hlRate(key(t))) });
  return { binanceMarks: bm, hyperliquidMarks: hm, binanceFunding: bf, hyperliquidFunding: hf };
}

test('waits until January 2027 plus the archive lag has passed', () => {
  assert.deepEqual(completedDecisionMonths(Date.UTC(2026, 11, 14)), []);
  assert.deepEqual(completedDecisionMonths(Date.UTC(2027, 1, 7, 23)), []);
  assert.deepEqual(completedDecisionMonths(Date.UTC(2027, 1, 8)), ['2027-01']);
  assert.deepEqual(completedDecisionMonths(Date.UTC(2027, 8, 1)), monthRange('2027-01', '2027-06'));
  assert.equal(evaluateStageB({}, ['X'], Date.UTC(2026, 11, 14)).status, 'WAITING');
});

test('data window starts at the signal month and ends after the last completed decision month', () => {
  const w = dataWindow(['2027-01', '2027-02']);
  assert.equal(w.startMonth, STAGE_B.signalMonth);
  assert.equal(w.endMonthExclusive, '2027-03');
  assert.equal(w.endMs, Date.UTC(2027, 2, 1) - 1);
});

test('interim result is pending; final result applies the stage B gate', () => {
  const rate = () => 0.00002; // ≈ 1.5 %/month, always above the entry threshold
  const ds = { X: asset('2026-12', '2027-06', rate) };
  const interim = evaluateStageB(ds, ['X'], Date.UTC(2027, 2, 9));
  assert.equal(interim.status, 'INTERIM');
  assert.equal(interim.decision, 'PENDING');
  assert.equal(interim.stageBGate.binding, false);
  const fin = evaluateStageB(ds, ['X'], Date.UTC(2027, 6, 9));
  assert.equal(fin.status, 'FINAL');
  assert.equal(fin.summary.roundTrips, 1);
  assert.ok(fin.summary.fundingToCost >= 1.5);
  assert.equal(fin.decision, 'V4_STAGE_B_PASS_PAPER_ONLY');
  assert.equal(fin.liveTrading, 'NOT_AUTHORIZED');
});

test('final result fails when funding does not cover stressed costs', () => {
  const rate = k => (k === '2026-12' ? 0.0000106 : 0); // ≈ 0.79 % signal, then nothing
  const fin = evaluateStageB({ X: asset('2026-12', '2027-06', rate) }, ['X'], Date.UTC(2027, 6, 9));
  assert.equal(fin.decision, 'V4_STAGE_B_FAIL');
  assert.ok(fin.stageBGate.reasons.includes('STRESS_NET_NOT_POSITIVE'));
});
