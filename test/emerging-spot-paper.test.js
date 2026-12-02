import {test} from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {replay, CONTRACT} from '../scripts/emerging-spot-paper/engine.mjs';

const DAY = 86_400_000;
const quote = (market, bid = 10, ask = 10, status = 'active', bidSize = 1000, askSize = 1000) =>
  ({market, bid, ask, status, bidSize, askSize});
const signal = (asset, at, cohort = 'recent_issue') =>
  ({asset, market: asset, cohort, rank: 500, firstSignalAt: at});
const event = (at, signals = [], quotes = []) => ({at, signals, quotes});
const run = events => replay({schema: CONTRACT, source: 'synthetic-fixture', events});
const btc = () => quote('BTC-USD', 100, 100);

test('fixture CLI reports immature cohorts and unavailable valuation without inventing fills', () => {
  const result = JSON.parse(execFileSync(process.execPath, [
    'scripts/emerging-spot-paper/run.mjs', 'scripts/emerging-spot-paper/fixture.json'
  ], {encoding: 'utf8'}));
  assert.deepEqual(result.maturity[7], {entered: 2, matured: 0, closed: 0});
  assert.equal(result.arms.hold7.cohorts.recent_issue.entries, 1);
  assert.equal(result.arms.hold7.cohorts.older_breakout.entries, 1);
  assert.equal(result.arms.hold7.netEquity, null);
  assert.equal(result.arms.hold7.holdings[1].status, 'illiquid');
  assert.equal(result.journal.filter(x => x.type === 'paired_entry').length, 2);
});

test('paired entries, calendar exits, trend exit and matched timestamps use observed full-size bids', () => {
  const r = run([
    event(0, [signal('a', 0)], [quote('a'), btc()]),
    event(DAY, [], [quote('a', 12, 12), btc()]),
    event(7 * DAY, [], [quote('a', 9, 9), btc()]),
    event(30 * DAY, [], [quote('a', 8, 8), btc()]),
    event(90 * DAY, [], [quote('a', 7, 7), btc()])
  ]);
  for (const p of ['hold7', 'hold30', 'hold90', 'trend']) {
    assert.equal(r.arms[p].closed.length, 1);
    assert.equal(r.arms[p].closed[0].enteredAt, 0);
    assert.ok(r.arms[p].closed[0].grossPnl > r.arms[p].closed[0].netPnl);
  }
  assert.equal(r.arms.trend.closed[0].exitedAt, 7 * DAY);
  assert.equal(r.matchedClosedComparisons.hold30[0].trendMinusFixedSeconds, -23 * DAY / 1000);
  assert.equal(r.maturity[90].matured, 1);
  assert.equal(r.arms.hold7.netExcludingBest, null);
});

test('first signal is final, cap and liquidity are enforced across arms', () => {
  const signals = Array.from({length: 6}, (_, i) => signal(`a${i}`, 0));
  const qs = signals.map(s => quote(s.market));
  const r = run([
    event(0, [...signals, signal('bad', 0)], [...qs, quote('bad', 10, 10, 'active', 1000, 1), btc()]),
    event(DAY, [signal('bad', DAY)], [quote('bad'), btc()])
  ]);
  assert.equal(r.entries.length, 5);
  assert.equal(r.journal.find(x => x.asset === 'a5').reason, 'paired_cash_or_exposure_limit');
  assert.equal(r.journal.find(x => x.asset === 'bad').reason, 'missing_full_size_ask');
  assert.ok(r.journal.some(x => x.type === 'duplicate_signal' && x.asset === 'bad'));
  for (const p of Object.values(r.arms)) assert.equal(p.cash, 500);
});

test('missing bids, delistings, illiquidity and stale marks cannot close positions', () => {
  const r = run([
    event(0, [signal('a', 0)], [quote('a'), btc()]),
    event(7 * DAY, [], [quote('a', null, 10, 'active', null), btc()]),
    event(8 * DAY, [], [quote('a', null, null, 'delisted', null, null), btc()]),
    event(9 * DAY, [], [quote('a', 10, 10, 'active', 1), btc()]),
    event(11 * DAY, [], [btc()])
  ]);
  assert.equal(r.arms.hold7.closed.length, 0);
  assert.equal(r.arms.hold7.netEquity, null);
  const reasons = r.journal.filter(x => x.policy === 'hold7').map(x => x.reason);
  for (const reason of ['missing_bid', 'delisted', 'illiquid', 'stale_valuation']) assert.ok(reasons.includes(reason));
  assert.equal(r.maturity[7].matured, 1);
  assert.equal(r.maturity[7].closed, 0);
});

test('rejects future-dated, out-of-order, non-fixture and crossed inputs', () => {
  assert.throws(() => run([event(0, [signal('a', 1)], [quote('a')])]), /Invalid first signal/);
  assert.throws(() => run([event(1), event(1)]), /chronological/);
  assert.throws(() => replay({schema: CONTRACT, source: 'live', events: [event(0)]}), /fixture/);
  assert.throws(() => run([event(0, [], [quote('a', 11, 10)])]), /Crossed/);
  assert.throws(() => run([event(0, [{...signal('a', 0), type: 'exit'}])]), /Invalid first signal/);
  assert.throws(() => run([event(0, [signal('a', 0), {...signal('b', 0), market: 'a'}])]), /Market identity/);
  assert.throws(() => run([event(0, [], [quote('a', 1e-100, 1)])]), /Invalid bid/);
});

test('gross and net cash reconcile with modeled fills and invalid marks recover only on new bids', () => {
  const r = run([
    event(0, [signal('a', 0)], [quote('a'), btc()]),
    event(DAY, [], [quote('a', null, 10, 'active', null), btc()]),
    event(2 * DAY, [], [btc()]),
    event(7 * DAY, [], [quote('a', 12, 12), btc()])
  ]);
  const entry = r.journal.find(x => x.type === 'paired_entry');
  const exit = r.arms.hold7.closed[0];
  assert.ok(Math.abs(exit.grossPnl - (entry.quantity * 12 - entry.raw)) < 1e-7);
  assert.ok(Math.abs(exit.netPnl - (entry.quantity * 12 * 0.999 * 0.999 - 100)) < 1e-7);
  assert.ok(Math.abs(r.arms.hold7.netEquity - (1000 + exit.netPnl)) < 1e-7);
  assert.ok(Math.abs(r.arms.hold7.grossEquity - (1000 + exit.grossPnl)) < 1e-7);
  assert.equal(r.arms.hold7.drawdownCoverage, 'partial');
});
