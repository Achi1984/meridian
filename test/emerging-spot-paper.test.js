import {test} from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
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
  assert.equal(result.historicalEvidence.status, 'insufficient_evidence');
  assert.equal(result.historicalEvidence.reportedSnapshot.emergingBandAssets, 899);
  assert.equal(result.historicalEvidence.reportedSnapshot.localArchiveAvailable, false);
  assert.equal(result.arms.hold7.maturePairedCount, 0);
  assert.equal(result.arms.hold7.realizedNetProceeds, 0);
  assert.equal(result.arms.hold7.realizedNetReturn, null);
  assert.equal(result.arms.hold7.unpricedCases.length, 1);
});

test('checked-in report reproduces the labeled synthetic input and historical evidence gap', () => {
  const report = execFileSync(process.execPath, [
    'research/run-emerging-spot-holding-replay.mjs'
  ], {encoding: 'utf8'});
  const saved = readFileSync('research/results/emerging-spot-holding-replay.json', 'utf8');
  assert.equal(report, saved);
  const result = JSON.parse(report);
  assert.equal(result.source, 'synthetic-fixture');
  assert.equal(result.historicalEvidence.status, 'insufficient_evidence');
  for (const days of [7, 30, 90]) {
    assert.equal(result.historicalEvidence.horizons[days].status, 'insufficient_evidence');
  }
  for (const arm of Object.values(result.arms)) {
    assert.equal(arm.pairedEntryCount, 2);
    assert.equal(arm.maturePairedCount, 0);
    assert.equal(arm.realizedNetProceeds, 0);
    assert.equal(arm.realizedNetReturn, null);
  }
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
  assert.equal(r.arms.hold90.maturePairedCount, 1);
  assert.equal(r.arms.hold90.realizedNetProceeds, r.arms.hold90.closed[0].netProceeds);
  assert.ok(Math.abs(r.arms.hold90.realizedNetReturn -
    r.arms.hold90.closed[0].netPnl / r.arms.hold90.closed[0].entryCost) < 1e-8);
  assert.equal(r.matchedClosedComparisons.hold30[0].trendMinusFixedSeconds, -23 * DAY / 1000);
  assert.equal(r.maturity[90].matured, 1);
  assert.equal(r.arms.hold7.netExcludingBest, null);
});

test('dropout remains managed, missing deadline quote stays pending, and later quote is not backfilled', () => {
  const r = run([
    event(0, [signal('dropout', 0)], [quote('dropout'), btc()]),
    event(DAY, [], [quote('dropout', 11, 11), btc()]),
    event(7 * DAY, [], [btc()]),
    event(8 * DAY, [], [quote('dropout', 12, 12), btc()])
  ]);
  assert.equal(r.entries.length, 1);
  assert.equal(r.arms.hold7.maturePairedCount, 1);
  assert.equal(r.arms.hold7.closed[0].exitedAt, 8 * DAY);
  assert.equal(r.arms.hold7.pendingExits.length, 0);
  assert.ok(r.journal.some(x => x.type === 'pending_exit' && x.policy === 'hold7' &&
    x.at === 7 * DAY && x.reason === 'missing_quote'));
  assert.ok(r.journal.some(x => x.type === 'pending_exit_resolved' && x.policy === 'hold7' &&
    x.resolvedAt === 8 * DAY));
  assert.equal(r.arms.hold30.maturePairedCount, 0);
  assert.equal(r.arms.hold30.openPositions[0].asset, 'dropout');
  assert.equal(r.journal.filter(x => x.type === 'paired_entry').length, 1);
  assert.equal(r.arms.hold7.realizedNetProceeds, r.arms.hold7.closed[0].netProceeds);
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
  assert.ok(r.excludedEvents.some(x => x.asset === 'bad' && x.reason === 'missing_full_size_ask'));
  assert.ok(r.excludedEvents.some(x => x.asset === 'bad' && x.reason === 'duplicate_signal'));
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
  assert.throws(() => run([event(0, [], [{...quote('a'), sourceTime: 1}])]), /snapshot/);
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

test('due exit without a quote is pending even with a recent indicative mark', () => {
  const r = run([
    event(0, [signal('a', 0)], [quote('a'), btc()]),
    event(7 * DAY - 60_000, [], [quote('a', 11, 11), btc()]),
    event(7 * DAY, [], [btc()])
  ]);
  assert.deepEqual(r.maturity[7], {entered: 1, matured: 1, closed: 0});
  assert.equal(r.arms.hold7.holdings[0].lastBidAt, 7 * DAY - 60_000);
  assert.equal(r.arms.hold7.holdings[0].status, 'valued');
  assert.equal(r.arms.hold7.holdings[0].valuationType, 'indicative_cached');
  assert.deepEqual(r.arms.hold7.pendingExits, [{
    asset: 'a', market: 'a', enteredAt: 0, dueAt: 7 * DAY,
    firstObservedAt: 7 * DAY, reason: 'missing_quote', lastObservedAt: 7 * DAY
  }]);
  assert.ok(r.journal.some(x => x.type === 'observation_issue' && x.policy === 'hold7' &&
    x.reason === 'missing_quote' && x.at === 7 * DAY));
  assert.equal(r.journal.filter(x => x.type === 'pending_exit' && x.policy === 'hold7').length, 1);
  assert.equal(r.arms.hold7.closed.length, 0);
  assert.equal(r.arms.hold7.valuationGaps, 0);
  assert.deepEqual(r.arms.hold30.pendingExits, []);
});

test('pending exit reports changing reasons and resolves exactly once on a full-size current bid', () => {
  const events = [
    event(0, [signal('a', 0)], [quote('a'), btc()]),
    event(7 * DAY - 60_000, [], [quote('a'), btc()]),
    event(7 * DAY, [], [btc()]),
    event(7 * DAY + 1, [], [btc()]),
    event(7 * DAY + 2, [], [quote('a', 10, 10, 'active', 1), btc()]),
    event(7 * DAY + 3, [], [quote('a', null, null, 'delisted', null, null), btc()]),
    event(7 * DAY + 4, [], [quote('a', null, 10, 'active', null), btc()])
  ];
  const pending = run(events);
  assert.equal(pending.arms.hold7.pendingExits[0].dueAt, 7 * DAY);
  assert.equal(pending.arms.hold7.pendingExits[0].firstObservedAt, 7 * DAY);
  assert.equal(pending.arms.hold7.pendingExits[0].reason, 'missing_bid');
  assert.equal(pending.arms.hold7.pendingExits[0].lastObservedAt, 7 * DAY + 4);
  assert.deepEqual(pending.matchedClosedComparisons.hold7, []);
  const issues = pending.journal.filter(x => x.type === 'observation_issue' && x.policy === 'hold7');
  assert.deepEqual(issues.map(x => x.reason),
    ['missing_quote', 'missing_quote', 'illiquid', 'delisted', 'missing_bid']);
  const initial = pending.journal.find(x => x.type === 'pending_exit' && x.policy === 'hold7');
  assert.equal(initial.reason, 'missing_quote');
  const r = run([...events, event(7 * DAY + 5, [], [quote('a', 8, 8), btc()]),
    event(7 * DAY + 6, [], [quote('a', 7, 7), btc()])]);
  assert.deepEqual(r.arms.hold7.pendingExits, []);
  assert.equal(r.arms.hold7.closed.length, 1);
  assert.equal(r.arms.hold7.closed[0].exitedAt, 7 * DAY + 5);
  const exits = r.journal.filter(x => x.type === 'exit' && x.policy === 'hold7');
  assert.equal(exits.length, 1);
  assert.equal(exits[0].bid, 8);
  const resolutions = r.journal.filter(x => x.type === 'pending_exit_resolved' && x.policy === 'hold7');
  assert.equal(resolutions.length, 1);
  assert.equal(resolutions[0].dueAt, 7 * DAY);
  assert.equal(resolutions[0].reason, 'missing_bid');
  assert.equal(resolutions[0].resolvedAt, 7 * DAY + 5);
  assert.equal(resolutions[0].fill.bid, 8);
  assert.equal(resolutions[0].fill.exitedAt, 7 * DAY + 5);
  assert.ok(Math.abs(r.arms.hold7.cash - (900 + resolutions[0].fill.netProceeds)) < 1e-7);
  assert.equal(r.matchedClosedComparisons.hold7.length, 1);
  assert.equal(r.matchedClosedComparisons.hold7[0].trendMinusFixedSeconds, 0);
});

test('all fixed horizons retain the original deadline when first observed late', () => {
  for (const days of [7, 30, 90]) {
    const r = run([
      event(0, [signal('a', 0)], [quote('a'), btc()]),
      event(days * DAY - 1, [], [quote('a'), btc()]),
      event(days * DAY + 10, [], [btc()])
    ]);
    const pending = r.arms[`hold${days}`].pendingExits[0];
    assert.equal(pending.dueAt, days * DAY);
    assert.equal(pending.firstObservedAt, days * DAY + 10);
    assert.equal(pending.reason, 'missing_quote');
  }
});

test('a full-size bid on the deadline fills directly without a pending exit', () => {
  const r = run([event(0, [signal('a', 0)], [quote('a'), btc()]),
    event(7 * DAY, [], [quote('a', 11, 11), btc()])]);
  assert.equal(r.arms.hold7.closed.length, 1);
  assert.deepEqual(r.arms.hold7.pendingExits, []);
  assert.equal(r.journal.some(x => x.policy === 'hold7' && x.type.startsWith('pending_exit')), false);
});

test('report declares the synthetic fee and impact assumptions separately from venue net quotes', () => {
  const r = run([event(0, [], [btc()])]);
  assert.deepEqual(r.costAssumptions, {
    model: 'synthetic_fixture',
    quoteBasis: 'gross_bid_ask_not_venue_net',
    feeRatePerSide: 0.001,
    adverseImpactRatePerSide: 0.001
  });
});
