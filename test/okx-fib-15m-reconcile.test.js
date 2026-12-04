import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import {reconcileOkxFib15m, renderOkxFib15mDiagnostic} from '../scripts/research/okx-fib-15m-reconcile.mjs';

const evidence = JSON.parse(await readFile(
  new URL('../research/evidence/okx-fib-demo-2026-12-01.json', import.meta.url), 'utf8'));

test('pinned 15m snapshot partitions all required categories without inferred costs or fills', () => {
  const result = reconcileOkxFib15m(evidence);

  assert.equal(result.frame, '15m');
  assert.deepEqual(result.counts, {
    paperSignals: 3,
    demoSignals: 2,
    paperClosed: 3,
    demoClosed: 2,
    matchedClosed: 2,
    executedMatchedClosed: 2,
    paperOnlySignals: 1,
    unfilledOrRejectedDemos: 0,
    openOrReservedDemos: 0,
    missingRequiredCostEvidence: 0,
    missingExecutionEvidence: 0,
    ambiguous: 0
  });
  assert.deepEqual(result.paperOnlySignals, [{bar: 1796091300000, side: 'buy', state: 'closed'}]);
  assert.ok(Math.abs(result.totals.observedDemoNetUSDC + 0.077252535) < 1e-12);
  assert.equal(result.totals.largestWinner, null);
  assert.equal(result.totals.largestWinnerContributionUSDC, 0);
  assert.ok(Math.abs(result.totals.demoNetWithoutLargestWinnerUSDC + 0.077252535) < 1e-12);
  assert.ok(result.matchedClosed.every(row => row.quantityNormalization.status === 'missing_demo_size_evidence'));

  const rendered = renderOkxFib15mDiagnostic(result);
  assert.match(rendered, /Executed matched closed pairs: 2/);
  assert.match(rendered, /Largest winner: none/);
  assert.match(rendered, /No missing cost field is inferred as zero/);
});

test('missing required cost fields stay missing and are never defaulted to zero', () => {
  const snapshot = structuredClone(evidence);
  const trade = snapshot.demo.find(row => row.frame === '15m' && row.side === 'buy');
  delete trade.fundingUSDC;

  const result = reconcileOkxFib15m(snapshot);
  const pair = result.matchedClosed.find(row => row.bar === trade.bar && row.side === trade.side);

  assert.equal(pair.demo.fundingUSDC, null);
  assert.equal(pair.deltas.fundingDeltaUSDC, null);
  assert.ok(pair.missingRequiredCostEvidence.includes('demo.fundingUSDC'));
  assert.equal(result.counts.missingRequiredCostEvidence, 1);
});

test('demo state buckets classify unfilled/rejected and open/reserved separately', () => {
  const snapshot = structuredClone(evidence);
  snapshot.paper.push({frame: '15m', bar: 1796150000000, side: 'buy', state: 'open'});
  snapshot.demo.push({frame: '15m', bar: 1796150000000, side: 'buy', state: 'reserved'});
  snapshot.demo.push({frame: '15m', bar: 1796160000000, side: 'sell', state: 'unfilled'});
  snapshot.demo.push({frame: '15m', bar: 1796170000000, side: 'buy', state: 'rejected', venueCode: '50036'});

  const result = reconcileOkxFib15m(snapshot);

  assert.equal(result.counts.paperSignals, 4);
  assert.equal(result.counts.demoSignals, 5);
  assert.equal(result.counts.paperOnlySignals, 1);
  assert.equal(result.counts.unfilledOrRejectedDemos, 2);
  assert.equal(result.counts.openOrReservedDemos, 1);
  assert.deepEqual(result.openOrReservedDemos, [{bar: 1796150000000, side: 'buy', state: 'reserved'}]);
  assert.deepEqual(result.unfilledOrRejectedDemos, [
    {bar: 1796160000000, side: 'sell', state: 'unfilled', venueCode: null},
    {bar: 1796170000000, side: 'buy', state: 'rejected', venueCode: '50036'}
  ]);
});

test('duplicate closed identities are marked ambiguous and excluded from execution counts', () => {
  const snapshot = structuredClone(evidence);
  snapshot.demo.push({...snapshot.demo[0], id: 'duplicate'});

  const result = reconcileOkxFib15m(snapshot);

  assert.equal(result.counts.matchedClosed, 1);
  assert.equal(result.counts.executedMatchedClosed, 1);
  assert.equal(result.counts.ambiguous, 3);
  assert.ok(result.ambiguous.some(row => row.source === 'paper' && row.bar === 1796001300000));
  assert.ok(result.ambiguous.some(row => row.source === 'demo' && row.bar === 1796001300000));
});

test('a venue-filled entry stays open until a closing receipt exists', () => {
  const snapshot = structuredClone(evidence);
  const entry = snapshot.demo.find(row => row.frame === '15m');
  entry.state = 'filled';
  const result = reconcileOkxFib15m(snapshot);
  assert.deepEqual(result.openOrReservedDemos, [{bar: entry.bar, side: entry.side, state: 'filled'}]);
  assert.equal(result.counts.matchedClosed, 1);
});

test('each normalized return uses its own PnL and an unknown paper net remains unknown', () => {
  const snapshot = structuredClone(evidence);
  const paper = snapshot.paper.find(row => row.frame === '15m');
  const pair = () => reconcileOkxFib15m(snapshot).matchedClosed.find(row => row.bar === paper.bar);
  assert.equal(pair().quantityNormalization.paperNormalizedNetPct,
    Number(paper.net) / (Number(paper.entry) * Number(snapshot.valuation.sizeBTC)) * 100);
  for (const missing of [null, '', ' ']) {
    paper.net = missing;
    const row = pair();
    assert.equal(row.paper.netBasis, null);
    assert.equal(row.deltas.totalDeltaUSDC, null);
    assert.equal(row.quantityNormalization.paperNormalizedNetPct, null);
  }
});
