import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import {reconcileFibReport, renderFibReconciliation} from '../scripts/research/compare-okx-fib-report.mjs';

const evidence = JSON.parse(await readFile(
  new URL('../research/evidence/okx-fib-demo-2026-12-01.json', import.meta.url), 'utf8'));

test('pinned Fib evidence reconciles every unique closed pair by frame, bar, and side', () => {
  const result = reconcileFibReport(evidence);

  assert.deepEqual(result.frames, {
    '15m': {paperClosed:3, demoClosed:2, uniquelyMatched:2, paperUnmatched:1, demoUnmatched:0, ambiguous:0},
    '30m': {paperClosed:2, demoClosed:1, uniquelyMatched:1, paperUnmatched:1, demoUnmatched:0, ambiguous:0},
    '1H': {paperClosed:2, demoClosed:0, uniquelyMatched:0, paperUnmatched:2, demoUnmatched:0, ambiguous:0},
    '4H': {paperClosed:1, demoClosed:0, uniquelyMatched:0, paperUnmatched:1, demoUnmatched:0, ambiguous:0}
  });
  assert.deepEqual(result.matches.map(({frame, bar, side}) => [frame, bar, side]), [
    ['15m', 1796001300000, 'sell'],
    ['15m', 1796079600000, 'buy'],
    ['30m', 1796090400000, 'buy']
  ]);
  assert.deepEqual(result.unmatchedPaper.map(({frame, bar, side}) => [frame, bar, side]), [
    ['4H', 1795867200000, 'buy'],
    ['1H', 1796004000000, 'buy'],
    ['30m', 1796079600000, 'buy'],
    ['15m', 1796091300000, 'buy'],
    ['1H', 1796090400000, 'buy']
  ]);
  assert.deepEqual(result.unmatchedDemo, []);
});

test('comparison exposes reported fills, missing trigger evidence, fees, funding, and normalized net', () => {
  const result = reconcileFibReport(evidence);
  const fifteenMinuteBuy = result.matches.find(match =>
    match.frame === '15m' && match.side === 'buy');
  const fifteenMinuteSell = result.matches.find(match =>
    match.frame === '15m' && match.side === 'sell');
  const thirtyMinuteBuy = result.matches.find(match => match.frame === '30m');

  assert.ok(Math.abs(fifteenMinuteSell.paper.modelFees - 0.00602134) < 1e-12);
  assert.ok(Math.abs(fifteenMinuteSell.entryDifference - 96.2) < 1e-8);
  assert.ok(Math.abs(fifteenMinuteSell.exitDifference + 73.1) < 1e-8);
  assert.equal(fifteenMinuteBuy.paper.exit, '61821.4');
  assert.equal(fifteenMinuteBuy.demo.exitFill, 59592);
  assert.ok(Math.abs(fifteenMinuteBuy.paper.modelFees - 0.00607107) < 1e-12);
  assert.equal(fifteenMinuteBuy.demo.entryFeeUSDC, '-0.00298275');
  assert.equal(fifteenMinuteBuy.demo.exitFeeUSDC, '-0.0029796');
  assert.equal(fifteenMinuteBuy.demo.fundingUSDC, '0');
  assert.equal(result.pnlCurrency.paper, 'unlabeled model value; USD-equivalent from USD price × BTC size');
  assert.equal(result.pnlCurrency.demo, 'USDC');
  assert.equal(fifteenMinuteBuy.demo.lastEntryFillContracts, null);
  assert.ok(Math.abs(fifteenMinuteBuy.demo.impliedSizeBTC - 0.0001) < 1e-12);
  assert.ok(fifteenMinuteBuy.paper.normalizedNetPct > 3.6);
  assert.ok(fifteenMinuteBuy.demo.normalizedNetPct < 0);
  assert.equal(thirtyMinuteBuy.demo.exitTrigger.state, 'live');
  assert.equal(thirtyMinuteBuy.demo.exitTrigger.actualSz, '0');
  assert.ok(Math.abs(thirtyMinuteBuy.paper.modelFees - 0.00597955) < 1e-12);
  assert.ok(Math.abs(thirtyMinuteBuy.entryDifference + 38.3) < 1e-8);
  assert.ok(Math.abs(thirtyMinuteBuy.exitDifference + 474.4) < 1e-8);
  assert.ok(result.missingEvidence.some(item => item.includes('confirmed exit is not attributable')));

  const report = renderFibReconciliation(result);
  assert.match(report, /Paper only: 1H bar 1796004000000 buy/);
  assert.match(report, /assumes USDC ≈ USD/);
  assert.match(report, /indicative only because demo size is inferred/);
  assert.match(report, /trigger\/configuration/);
});

test('duplicate identities are marked ambiguous and never emitted as pairs', () => {
  const result = reconcileFibReport({
    ...evidence,
    demo: [...evidence.demo, {...evidence.demo[0], id: 'duplicate'}]
  });

  assert.equal(result.matches.length, 2);
  assert.equal(result.frames['15m'].ambiguous, 3);
  assert.equal(result.unmatchedDemo.length, 0);
  assert.match(renderFibReconciliation(result), /Ambiguous demo record: 15m bar 1796001300000 sell/);
});

test('open records and invalid identities are excluded from closed reconciliation', () => {
  const result = reconcileFibReport({
    ...evidence,
    paper: [...evidence.paper, {...evidence.paper[0], state: 'open'}, {...evidence.paper[0], frame: '2m'}],
    demo: [...evidence.demo, {...evidence.demo[0], state: 'tracking'}]
  });

  assert.equal(result.frames['4H'].paperClosed, 1);
  assert.equal(result.frames['15m'].demoClosed, 2);
});

test('demo after-fee results remain separate until final net and funding are recorded', () => {
  const snapshot = structuredClone(evidence);
  const trade = snapshot.demo.find(row => row.frame === '15m' && row.side === 'buy');
  const pair = () => reconcileFibReport(snapshot).matches.find(row =>
    row.frame === trade.frame && row.bar === trade.bar).demo;
  delete trade.demoNetUSDC;
  delete trade.fundingUSDC;
  assert.equal(pair().preFundingUSDC, '-0.01226235');
  assert.equal(pair().netUSDC, null);
  assert.equal(pair().normalizedNetPct, null);

  trade.demoNetUSDC = null;
  trade.afterFees = null;
  trade.fundingUSDC = '0';
  assert.equal(pair().preFundingUSDC, null);
  assert.equal(pair().netUSDC, null);
  assert.equal(pair().normalizedNetPct, null);

  trade.demoNetUSDC = '0';
  trade.fundingUSDC = null;
  assert.equal(pair().netUSDC, null);
  trade.fundingUSDC = 0;
  assert.equal(pair().netUSDC, '0');
  assert.equal(pair().normalizedNetPct, 0);
});

test('reports execution quantities in contracts and keeps order sizes separate', () => {
  const snapshot = structuredClone(evidence);
  const trade = snapshot.demo.find(row => row.frame === '15m' && row.side === 'buy');
  const pair = () => reconcileFibReport(snapshot).matches.find(row =>
    row.frame === trade.frame && row.bar === trade.bar).demo;
  trade.okxEntryFill = {sz: '1'};
  assert.equal(pair().lastEntryFillContracts, null);
  for (const fillFields of [{fillSz: '1'}, {okxEntryFill: {sz: '8', fillSz: '1'}}]) {
    const row = {...trade, ...fillFields};
    const report = reconcileFibReport({...snapshot, demo: [row]});
    const result = report.matches[0].demo;
    assert.equal(result.lastEntryFillContracts, '1');
    assert.ok(Math.abs(result.impliedSizeBTC - 0.0001) < 1e-12);
    assert.ok(Math.abs(result.normalizedNetPct + 0.20555443801860696) < 1e-10);
    assert.match(renderFibReconciliation(report), /0[.]00010000 BTC implied; last entry fill [(]contracts[)]: 1/);
  }
});
