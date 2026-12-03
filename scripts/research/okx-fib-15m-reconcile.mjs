#!/usr/bin/env node
import {readFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {matchFibDemo} from '../../v11/okx-demo-report.js';

const FRAME = '15m';
const CLOSED = 'closed';
const REQUIRED_COST_FIELDS = ['entryFeeUSDC', 'exitFeeUSDC', 'afterFees', 'fundingUSDC', 'demoNetUSDC'];

function identity(trade) {
  if (trade?.frame !== FRAME || !Number.isSafeInteger(trade.bar) || !['buy', 'sell'].includes(trade.side)) {
    return null;
  }
  return `${trade.bar}|${trade.side}`;
}

function hasRecordedNumber(value) {
  return (typeof value === 'number' || (typeof value === 'string' && value.trim() !== '')) &&
    Number.isFinite(Number(value));
}

function finitePositive(value) {
  const number = Number(value);
  return Number.isFinite(number) && number > 0 ? number : null;
}

function finiteOrNull(value) {
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function quantityNormalization(paperSizeBtc, paperEntry, demo, demoNet) {
  const demoSizeBtc = finitePositive(demo.sizeBTC ?? demo.fillSizeBTC ?? demo.filledSizeBTC);
  const entryFill = finitePositive(demo.fill);
  const paperNorm = paperSizeBtc !== null && finitePositive(paperEntry) !== null && hasRecordedNumber(demoNet)
    ? Number(demoNet) / (Number(paperEntry) * paperSizeBtc) * 100 : null;

  if (demoSizeBtc === null) {
    const contracts = demo?.okxEntryFill?.fillSz ?? demo.fillSz ?? null;
    return {
      status: contracts == null ? 'missing_demo_size_evidence' : 'contracts_without_verified_btc_conversion',
      paperNormalizedNetPct: paperNorm,
      demoNormalizedNetPct: null,
      reportedContracts: contracts
    };
  }
  if (paperSizeBtc === null || entryFill === null || !hasRecordedNumber(demoNet)) {
    return {
      status: 'insufficient_inputs',
      paperNormalizedNetPct: paperNorm,
      demoNormalizedNetPct: null,
      reportedContracts: demo?.okxEntryFill?.fillSz ?? demo.fillSz ?? null
    };
  }
  return {
    status: 'normalized',
    paperNormalizedNetPct: paperNorm,
    demoNormalizedNetPct: Number(demoNet) / (entryFill * demoSizeBtc) * 100,
    demoToPaperSizeRatio: demoSizeBtc / paperSizeBtc,
    reportedContracts: demo?.okxEntryFill?.fillSz ?? demo.fillSz ?? null
  };
}

function classifyMissingCosts(paper, demo) {
  const missing = [];
  for (const field of REQUIRED_COST_FIELDS) {
    if (!hasRecordedNumber(demo?.[field])) missing.push(`demo.${field}`);
  }
  if (!hasRecordedNumber(paper?.net)) missing.push('paper.net');
  return missing;
}

function rowForPair(paper, demo, paperSizeBtc) {
  const entryFill = finitePositive(demo.fill);
  const exitFill = finitePositive(demo.okxExitFill?.avgPx ?? demo.exit);
  const executionEvidenceMissing = [];
  if (entryFill === null) executionEvidenceMissing.push('demo.fill');
  if (exitFill === null) executionEvidenceMissing.push('demo.exit/okxExitFill.avgPx');

  const paperBasis = finiteOrNull(paper.net);
  const demoAfterFees = hasRecordedNumber(demo.afterFees) ? Number(demo.afterFees) : null;
  const demoFunding = hasRecordedNumber(demo.fundingUSDC) ? Number(demo.fundingUSDC) : null;
  const demoNet = hasRecordedNumber(demo.demoNetUSDC) ? Number(demo.demoNetUSDC) : null;
  const fundingConsistency = (demoAfterFees !== null && demoFunding !== null && demoNet !== null)
    ? Math.abs((demoAfterFees + demoFunding) - demoNet) <= 1e-12 : null;

  const missingCostEvidence = classifyMissingCosts(paper, demo);
  return {
    frame: FRAME,
    bar: paper.bar,
    side: paper.side,
    paper: {
      entry: paper.entry ?? null,
      exit: paper.exit ?? null,
      netBasis: paperBasis
    },
    demo: {
      entryFill: demo.fill ?? null,
      exitFill: demo.okxExitFill?.avgPx ?? demo.exit ?? null,
      state: demo.state,
      entryFeeUSDC: demo.entryFeeUSDC ?? null,
      exitFeeUSDC: demo.exitFeeUSDC ?? null,
      afterFeesUSDC: demoAfterFees,
      fundingUSDC: demoFunding,
      netUSDC: demoNet
    },
    deltas: {
      basisDeltaUSDC: paperBasis !== null && demoAfterFees !== null ? demoAfterFees - paperBasis : null,
      fundingDeltaUSDC: demoFunding,
      totalDeltaUSDC: paperBasis !== null && demoNet !== null ? demoNet - paperBasis : null
    },
    quantityNormalization: quantityNormalization(paperSizeBtc, paper.entry, demo, demoNet),
    executionEvidence: {
      status: executionEvidenceMissing.length ? 'missing' : 'present',
      missing: executionEvidenceMissing
    },
    missingRequiredCostEvidence: missingCostEvidence,
    fundingNetConsistency: fundingConsistency
  };
}

export function reconcileOkxFib15m(report) {
  if (!report || !Array.isArray(report.paper) || !Array.isArray(report.demo)) {
    throw new TypeError('Fib report must contain paper and demo arrays');
  }
  const paperSizeBtc = finitePositive(report.valuation?.sizeBTC);
  const paperSignals = report.paper.filter(trade => identity(trade));
  const demoSignals = report.demo.filter(trade => identity(trade));
  const paperByKey = new Map();
  const demoByKey = new Map();
  for (const trade of paperSignals) {
    const key = identity(trade);
    paperByKey.set(key, (paperByKey.get(key) ?? 0) + 1);
  }
  for (const trade of demoSignals) {
    const key = identity(trade);
    demoByKey.set(key, (demoByKey.get(key) ?? 0) + 1);
  }

  const closedPaper = paperSignals.filter(trade => trade.state === CLOSED);
  const closedDemo = demoSignals.filter(trade => trade.state === CLOSED);

  const matchedClosed = [];
  const paperOnlySignals = [];
  const ambiguous = [];

  for (const paper of closedPaper) {
    const key = identity(paper);
    const demo = matchFibDemo(paper, closedDemo);
    if ((paperByKey.get(key) ?? 0) !== 1 || (demoByKey.get(key) ?? 0) > 1) {
      ambiguous.push({bar: paper.bar, side: paper.side, source: 'paper'});
      continue;
    }
    if (demo) {
      matchedClosed.push(rowForPair(paper, demo, paperSizeBtc));
    }
  }

  for (const paper of paperSignals) {
    const key = identity(paper);
    if ((demoByKey.get(key) ?? 0) === 0) {
      paperOnlySignals.push({bar: paper.bar, side: paper.side, state: paper.state ?? null});
    }
  }

  for (const demo of closedDemo) {
    const key = identity(demo);
    if ((paperByKey.get(key) ?? 0) !== 1 || (demoByKey.get(key) ?? 0) > 1) {
      ambiguous.push({bar: demo.bar, side: demo.side, source: 'demo'});
    }
  }

  const unfilledOrRejectedDemos = demoSignals
    .filter(trade => trade.state === 'unfilled' || trade.state === 'rejected')
    .map(trade => ({bar: trade.bar, side: trade.side, state: trade.state, venueCode: trade.venueCode ?? null}));
  const openOrReservedDemos = demoSignals
    .filter(trade => trade.state === 'open' || trade.state === 'reserved')
    .map(trade => ({bar: trade.bar, side: trade.side, state: trade.state}));

  const missingRequiredCostEvidence = matchedClosed
    .filter(row => row.missingRequiredCostEvidence.length > 0)
    .map(row => ({bar: row.bar, side: row.side, missing: row.missingRequiredCostEvidence}));
  const missingExecutionEvidence = matchedClosed
    .filter(row => row.executionEvidence.status === 'missing')
    .map(row => ({bar: row.bar, side: row.side, missing: row.executionEvidence.missing}));

  const observedDemoNetRows = matchedClosed.filter(row => row.demo.netUSDC !== null);
  const totalDemoNetUSDC = observedDemoNetRows.reduce((sum, row) => sum + row.demo.netUSDC, 0);
  const winners = observedDemoNetRows.filter(row => row.demo.netUSDC > 0);
  const largestWinner = winners.length
    ? winners.reduce((best, row) => (best == null || row.demo.netUSDC > best.demo.netUSDC ? row : best), null)
    : null;
  const largestWinnerContributionUSDC = largestWinner ? largestWinner.demo.netUSDC : 0;
  const demoNetWithoutLargestWinnerUSDC = totalDemoNetUSDC - largestWinnerContributionUSDC;

  return {
    source: report.source ?? null,
    instrument: report.instrument ?? null,
    asOf: report.asOf ?? null,
    frame: FRAME,
    paperSizeBtc,
    counts: {
      paperSignals: paperSignals.length,
      demoSignals: demoSignals.length,
      paperClosed: closedPaper.length,
      demoClosed: closedDemo.length,
      matchedClosed: matchedClosed.length,
      executedMatchedClosed: matchedClosed.filter(row => row.executionEvidence.status === 'present').length,
      paperOnlySignals: paperOnlySignals.length,
      unfilledOrRejectedDemos: unfilledOrRejectedDemos.length,
      openOrReservedDemos: openOrReservedDemos.length,
      missingRequiredCostEvidence: missingRequiredCostEvidence.length,
      missingExecutionEvidence: missingExecutionEvidence.length,
      ambiguous: ambiguous.length
    },
    matchedClosed,
    paperOnlySignals,
    unfilledOrRejectedDemos,
    openOrReservedDemos,
    missingRequiredCostEvidence,
    missingExecutionEvidence,
    ambiguous,
    totals: {
      observedDemoNetUSDC: totalDemoNetUSDC,
      observedDemoNetRows: observedDemoNetRows.length,
      largestWinner: largestWinner ? {
        bar: largestWinner.bar,
        side: largestWinner.side,
        netUSDC: largestWinner.demo.netUSDC
      } : null,
      largestWinnerContributionUSDC,
      demoNetWithoutLargestWinnerUSDC
    },
    notes: [
      'Only 15m records are included; all other frames are ignored.',
      'Closed matching uses existing matchFibDemo() identity (frame, bar, side).',
      'No missing cost field is inferred as zero.',
      'Execution is not inferred when entry/exit fill evidence is absent.',
      'Quantity normalization requires explicit BTC size evidence; contract-only sizes are not converted implicitly.'
    ]
  };
}

function fmt(value, digits = 9) {
  return Number.isFinite(value) ? value.toFixed(digits) : 'unknown';
}

export function renderOkxFib15mDiagnostic(result) {
  const lines = [
    '# OKX Fib 15m paper/demo diagnostic',
    '',
    `- Instrument: \`${result.instrument}\``,
    `- Snapshot as-of: \`${new Date(result.asOf).toISOString()}\``,
    `- Source blob: \`${result.source?.gitBlobSha ?? 'not pinned'}\``,
    `- 15m paper signals: ${result.counts.paperSignals}; 15m demo records: ${result.counts.demoSignals}; matched closed pairs: ${result.counts.matchedClosed}; executed matched closed pairs: ${result.counts.executedMatchedClosed}.`,
    '',
    '## Required partitions',
    '',
    `- Executed matched closed pairs: ${result.counts.executedMatchedClosed}`,
    `- Paper-only signals: ${result.counts.paperOnlySignals}`,
    `- Demo unfilled/rejected: ${result.counts.unfilledOrRejectedDemos}`,
    `- Demo open/reserved: ${result.counts.openOrReservedDemos}`,
    `- Records missing required cost evidence: ${result.counts.missingRequiredCostEvidence}`,
    '',
    '## Matched closed comparison',
    '',
    '| Bar (UTC) | Side | Paper basis net | Demo after fees | Demo funding | Demo net | Basis delta | Funding delta | Total delta | Qty normalization |',
    '|---|---|---:|---:|---:|---:|---:|---:|---:|---|'
  ];

  for (const row of result.matchedClosed) {
    lines.push(`| ${new Date(row.bar).toISOString()} | ${row.side} | ${fmt(row.paper.netBasis)} | ${fmt(row.demo.afterFeesUSDC)} | ${fmt(row.demo.fundingUSDC)} | ${fmt(row.demo.netUSDC)} | ${fmt(row.deltas.basisDeltaUSDC)} | ${fmt(row.deltas.fundingDeltaUSDC)} | ${fmt(row.deltas.totalDeltaUSDC)} | ${row.quantityNormalization.status} |`);
  }
  if (!result.matchedClosed.length) lines.push('| none | — | — | — | — | — | — | — | — | — |');

  lines.push('', '## Largest winner concentration', '');
  lines.push(`- Total observed demo net (matched closed with recorded demo net): ${fmt(result.totals.observedDemoNetUSDC)} USDC across ${result.totals.observedDemoNetRows} rows.`);
  if (result.totals.largestWinner) {
    lines.push(`- Largest winner: bar ${result.totals.largestWinner.bar} ${result.totals.largestWinner.side}, ${fmt(result.totals.largestWinner.netUSDC)} USDC.`);
  } else {
    lines.push('- Largest winner: none (no positive demo-net row).');
  }
  lines.push(`- Largest-winner contribution: ${fmt(result.totals.largestWinnerContributionUSDC)} USDC.`);
  lines.push(`- Demo net without largest winner: ${fmt(result.totals.demoNetWithoutLargestWinnerUSDC)} USDC.`);

  lines.push('', '## Evidence gaps', '');
  for (const row of result.missingRequiredCostEvidence) {
    lines.push(`- Missing required cost evidence: bar ${row.bar} ${row.side} -> ${row.missing.join(', ')}`);
  }
  for (const row of result.missingExecutionEvidence) {
    lines.push(`- Missing execution evidence: bar ${row.bar} ${row.side} -> ${row.missing.join(', ')}`);
  }
  if (!result.missingRequiredCostEvidence.length && !result.missingExecutionEvidence.length) {
    lines.push('- None in this snapshot.');
  }

  lines.push('', '## Detail lists', '');
  for (const row of result.paperOnlySignals) {
    lines.push(`- Paper only: bar ${row.bar} ${row.side} (${row.state ?? 'unknown state'})`);
  }
  for (const row of result.unfilledOrRejectedDemos) {
    lines.push(`- Demo ${row.state}: bar ${row.bar} ${row.side}${row.venueCode ? ` (venueCode ${row.venueCode})` : ''}`);
  }
  for (const row of result.openOrReservedDemos) {
    lines.push(`- Demo ${row.state}: bar ${row.bar} ${row.side}`);
  }
  for (const row of result.ambiguous) {
    lines.push(`- Ambiguous ${row.source}: bar ${row.bar} ${row.side}`);
  }
  if (!result.paperOnlySignals.length && !result.unfilledOrRejectedDemos.length &&
      !result.openOrReservedDemos.length && !result.ambiguous.length) {
    lines.push('- None.');
  }

  lines.push('', '## Method constraints', '');
  for (const note of result.notes) lines.push(`- ${note}`);

  lines.push('');
  return lines.join('\n');
}

async function main() {
  const path = process.argv[2];
  if (!path) {
    throw new Error('Usage: node scripts/research/okx-fib-15m-reconcile.mjs <fib-demo.json>');
  }
  const report = JSON.parse(await readFile(path, 'utf8'));
  process.stdout.write(renderOkxFib15mDiagnostic(reconcileOkxFib15m(report)) + '\n');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(error => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
