import test from 'node:test';
import assert from 'node:assert/strict';
import { replayAsset } from '../research/persistent-funding-spread-v4-crosscheck.js';

const cycle = (month, fundingUsd, basisUsd = 0) => ({ asset: 'X', month, pnl: { fundingUsd, basisUsd } });

test('enters only after a month above 0.78 %, holds while positive, one round trip', () => {
  const months = ['2024-01', '2024-02', '2024-03', '2024-04', '2024-05'];
  // differentials: 1.0 %, 0.3 %, 0.2 %, -0.1 %, 0.5 %
  const cycles = [cycle('2024-01', 100), cycle('2024-02', 30), cycle('2024-03', 20),
                  cycle('2024-04', -10), cycle('2024-05', 50)];
  const r = replayAsset(cycles, months);
  // Feb: open (Jan 1.0 %), Mar: hold (Feb 0.3 %), Apr: hold (Mar 0.2 %), May: close (Apr -0.1 %)
  assert.deepEqual(r.monthly.map(m => m.active), [false, true, true, true, false]);
  assert.equal(r.roundTrips, 1);
  assert.equal(r.funding, 30 + 20 - 10);
  assert.equal(r.costs, 32);
  assert.equal(r.net, 40 - 32);
});

test('below-threshold month never opens a flat position', () => {
  const r = replayAsset([cycle('2024-01', 70), cycle('2024-02', 70)], ['2024-01', '2024-02']);
  assert.equal(r.roundTrips, 0);
  assert.equal(r.net, 0);
});

test('missing month fails closed and costs the exit; open position is closed at the end', () => {
  const months = ['2024-01', '2024-02', '2024-03', '2024-04', '2024-05'];
  const r = replayAsset([cycle('2024-01', 100), cycle('2024-02', 90), cycle('2024-04', 100),
                         cycle('2024-05', 90)], months);
  assert.deepEqual(r.monthly.map(m => m.active), [false, true, false, false, true]);
  assert.equal(r.roundTrips, 2);
});
