#!/usr/bin/env node
import {readFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {matchFibDemo} from '../../v11/okx-demo-report.js';

export const FRAMES = ['15m', '30m', '1H', '4H'];

function identity(trade) {
  if (!FRAMES.includes(trade?.frame) || !Number.isSafeInteger(trade.bar) ||
      !['buy', 'sell'].includes(trade.side)) return null;
  return `${trade.frame}|${trade.bar}|${trade.side}`;
}

function finitePositive(value) {
  const number = Number(value);
  return Number.isFinite(number) && number > 0 ? number : null;
}

function isRecordedAmount(value) {
  return (typeof value === 'number' || (typeof value === 'string' && value.trim() !== '')) &&
    Number.isFinite(Number(value));
}

function normalizedNet(net, entry, size) {
  if (!isRecordedAmount(net)) return null;
  const pnl = Number(net);
  const price = finitePositive(entry);
  const quantity = finitePositive(size);
  return Number.isFinite(pnl) && price !== null && quantity !== null
    ? pnl / (price * quantity) * 100 : null;
}

function pairedEvidence(paper, demo, paperSize, paperFeeRate) {
  const sideSign = paper.side === 'buy' ? 1 : -1;
  const paperEntry = finitePositive(paper.entry);
  const demoEntry = finitePositive(demo.fill);
  const demoExit = finitePositive(demo.okxExitFill?.avgPx ?? demo.exit);
  const gross = Number(demo.grossUSDC);
  const signedMove = demoEntry !== null && demoExit !== null
    ? sideSign * (demoExit - demoEntry) : 0;
  const impliedDemoSize = Number.isFinite(gross) && signedMove !== 0
    ? gross / signedMove : null;
  const demoSize = impliedDemoSize > 0 ? impliedDemoSize : null;
  const demoNet = isRecordedAmount(demo.demoNetUSDC) && isRecordedAmount(demo.fundingUSDC)
    ? demo.demoNetUSDC : null;
  // Mirrors close_paper(): one fixed size and fee rate applied at entry and exit.
  const paperModelFees = paperEntry !== null && finitePositive(paper.exit) !== null &&
      paperSize !== null && paperFeeRate !== null
    ? (paperEntry + finitePositive(paper.exit)) * paperSize * paperFeeRate : null;

  return {
    frame: paper.frame,
    bar: paper.bar,
    side: paper.side,
    paper: {
      entry: paper.entry,
      stop: paper.stop,
      target: paper.target,
      entryQuote: paper.firstEntryQuote ?? null,
      exit: paper.exit,
      exitReason: paper.exitReason ?? null,
      netUsdEquivalent: paper.net,
      modelFees: paperModelFees,
      normalizedNetPct: normalizedNet(paper.net, paper.entry, paperSize)
    },
    demo: {
      entryFill: demo.fill,
      exitFill: demoExit,
      stop: demo.stop,
      target: demo.target,
      entryFillAt: demo.entryFillAt ?? null,
      entryOrder: demo.entryOrder ?? null,
      exitFillAt: demo.okxExitFill?.fillTime ?? demo.exitFillAt ?? null,
      exitOrder: demo.okxExitFill?.ordId ?? demo.exitOrder ?? null,
      exitTrigger: demo.okxExitTrigger ?? null,
      // OKX fillSz measures the last execution in venue units. sz is an order size.
      lastEntryFillContracts: demo.okxEntryFill?.fillSz ?? demo.fillSz ?? null,
      impliedSizeBTC: demoSize,
      sizeDerivation: demoSize === null ? null : 'grossUSDC / side-adjusted (exitFill - entryFill)',
      entryFeeUSDC: demo.entryFeeUSDC ?? null,
      exitFeeUSDC: demo.exitFeeUSDC ?? null,
      grossUSDC: demo.grossUSDC ?? null,
      fundingUSDC: demo.fundingUSDC ?? null,
      preFundingUSDC: isRecordedAmount(demo.afterFees) ? demo.afterFees : null,
      netUSDC: demoNet,
      normalizedNetPct: normalizedNet(demoNet, demo.fill, demoSize)
    },
    exitDifference: paper.exit && demoExit !== null
      ? sideSign * (demoExit - Number(paper.exit)) : null,
    entryDifference: paperEntry !== null && demoEntry !== null
      ? sideSign * (demoEntry - paperEntry) : null
  };
}

export function reconcileFibReport(report) {
  if (!report || !Array.isArray(report.paper) || !Array.isArray(report.demo)) {
    throw new TypeError('Fib report must contain paper and demo arrays');
  }
  const papers = report.paper.filter(trade => trade?.state === 'closed' && identity(trade));
  const demos = report.demo.filter(trade => trade?.state === 'closed' && identity(trade));
  const paperCounts = new Map();
  for (const paper of papers) {
    const key = identity(paper);
    paperCounts.set(key, (paperCounts.get(key) ?? 0) + 1);
  }
  const demoCounts = new Map();
  for (const demo of demos) {
    const key = identity(demo);
    demoCounts.set(key, (demoCounts.get(key) ?? 0) + 1);
  }

  const matches = [];
  const unmatchedPaper = [];
  const ambiguous = [];
  for (const paper of papers) {
    const key = identity(paper);
    const candidates = demos.filter(demo => identity(demo) === key);
    const demo = matchFibDemo(paper, demos);
    if (paperCounts.get(key) !== 1 || candidates.length > 1) {
      ambiguous.push({side: 'paper', frame: paper.frame, bar: paper.bar, direction: paper.side});
    } else if (demo) {
      matches.push(pairedEvidence(paper, demo,
        finitePositive(report.valuation?.sizeBTC), finitePositive(report.valuation?.feeRate)));
    } else {
      unmatchedPaper.push({
        frame: paper.frame, bar: paper.bar, side: paper.side,
        reason: candidates.length ? 'no unique closed demo record' : 'no closed demo record'
      });
    }
  }

  const matchedKeys = new Set(matches.map(match => `${match.frame}|${match.bar}|${match.side}`));
  const unmatchedDemo = [];
  for (const demo of demos) {
    const key = identity(demo);
    if (matchedKeys.has(key)) continue;
    if ((paperCounts.get(key) ?? 0) > 1 || demoCounts.get(key) > 1) {
      ambiguous.push({side: 'demo', frame: demo.frame, bar: demo.bar, direction: demo.side});
    } else {
      unmatchedDemo.push({
        frame: demo.frame, bar: demo.bar, side: demo.side,
        reason: (paperCounts.get(key) ?? 0) ? 'no unique closed paper record' : 'no closed paper record'
      });
    }
  }

  const frames = Object.fromEntries(FRAMES.map(frame => [frame, {
    paperClosed: papers.filter(trade => trade.frame === frame).length,
    demoClosed: demos.filter(trade => trade.frame === frame).length,
    uniquelyMatched: matches.filter(match => match.frame === frame).length,
    paperUnmatched: unmatchedPaper.filter(item => item.frame === frame).length,
    demoUnmatched: unmatchedDemo.filter(item => item.frame === frame).length,
    ambiguous: ambiguous.filter(item => item.frame === frame).length
  }]));
  const missingEvidence = [];
  for (const match of matches) {
    const signal = `${match.frame} bar ${match.bar}`;
    if (match.paper.exitReason === null) {
      missingEvidence.push(`Paper exit reason is not recorded for ${signal}.`);
    }
    if (match.demo.lastEntryFillContracts === null) {
      missingEvidence.push(`Venue-reported filled size is absent for ${signal}; implied size is not a venue receipt.`);
    } else {
      missingEvidence.push(`Last entry fill for ${signal} is in contracts; the report supplies no verified conversion to BTC.`);
    }
    if (match.demo.exitTrigger === null) {
      missingEvidence.push(`OKX trigger/configuration and venue exit reason are absent for ${signal}.`);
    } else if (match.demo.exitTrigger.state !== 'effective') {
      missingEvidence.push(`Trigger state is ${match.demo.exitTrigger.state ?? 'unknown'} for ${signal}; the confirmed exit is not attributable to an effective trigger from this record.`);
    } else if (!match.demo.exitTrigger.actualSide || !match.demo.exitTrigger.actualPx ||
        !match.demo.exitTrigger.triggerTime) {
      missingEvidence.push(`Trigger is marked effective but side, price, or time is missing for ${signal}; exact trigger attribution remains unknown.`);
    }
  }
  if (matches.some(match => match.paper.netUsdEquivalent !== null)) {
    missingEvidence.push('Per-order paper fee fields are absent; paper net is a model result using valuation sizeBTC and feeRate.');
  }
  return {
    source: report.source ?? null,
    instrument: report.instrument ?? null,
    asOf: report.asOf ?? null,
    pnlCurrency: {
      paper: 'unlabeled model value; USD-equivalent from USD price × BTC size',
      demo: 'USDC'
    },
    priceCurrency: 'USD',
    paperSizeBTC: finitePositive(report.valuation?.sizeBTC),
    paperFeeRate: finitePositive(report.valuation?.feeRate),
    normalizedReturnAssumption: 'USDC is treated as USD for notional normalization; no FX observation is present.',
    frames,
    matches,
    unmatchedPaper,
    unmatchedDemo,
    ambiguous,
    missingEvidence
  };
}

function fmt(value, digits = 6) {
  return value == null || !Number.isFinite(Number(value)) ? 'unknown' :
    Number(value).toFixed(digits);
}

export function renderFibReconciliation(result) {
  const lines = [
    '# OKX Fib paper/demo closed-trade reconciliation',
    '',
    `- Instrument: \`${result.instrument}\` (signal prices in USD; demo PnL/fees/funding are USDC; paper \`net\` has no currency field and is USD-equivalent by its price × BTC formula).`,
    `- Report as-of: \`${new Date(result.asOf).toISOString()}\`.`,
    `- Source blob: \`${result.source?.gitBlobSha ?? 'not pinned'}\`; SHA-256: \`${result.source?.sha256 ?? 'not pinned'}\`.`,
    '- Method: closed records only; exact frame + bar + side identity; existing `matchFibDemo()` rejects non-unique demo identities.',
    '- Normalized net return = reported net / (USD entry price × BTC size) × 100; indicative only because demo size is inferred, not venue-reported. Paper uses report `valuation.sizeBTC`. Comparing the resulting percentages assumes USDC ≈ USD; no FX observation is present.',
    `- Coverage: ${Object.values(result.frames).reduce((sum, frame) => sum + frame.paperClosed, 0)} closed paper, ${Object.values(result.frames).reduce((sum, frame) => sum + frame.demoClosed, 0)} closed demo, ${result.matches.length} unique pairs, ${result.unmatchedPaper.length} unmatched paper, ${result.unmatchedDemo.length} unmatched demo, ${result.ambiguous.length} ambiguous.`,
    '',
    '## Counts by frame',
    '',
    '| Frame | Closed paper | Closed demo | Unique pairs | Paper unmatched | Demo unmatched | Ambiguous |',
    '|---|---:|---:|---:|---:|---:|---:|'
  ];
  for (const frame of FRAMES) {
    const counts = result.frames[frame];
    lines.push(`| ${frame} | ${counts.paperClosed} | ${counts.demoClosed} | ${counts.uniquelyMatched} | ${counts.paperUnmatched} | ${counts.demoUnmatched} | ${counts.ambiguous} |`);
  }
  lines.push('', '## Matched outcomes', '');
  if (!result.matches.length) lines.push('No unique closed pairs.');
  for (const match of result.matches) {
    const label = `${match.frame} · ${new Date(match.bar).toISOString()} · ${match.side}`;
    lines.push(`### ${label}`);
    lines.push('');
    lines.push(`| Evidence | Paper | Demo |`);
    lines.push('|---|---:|---:|');
    lines.push(`| Entry | ${match.paper.entry}${match.paper.entryQuote ? ` (quote bid ${match.paper.entryQuote.bid}, ask ${match.paper.entryQuote.ask})` : ''} | ${match.demo.entryFill} (${match.demo.entryFillAt ?? 'time unknown'}; order ${match.demo.entryOrder ?? 'unknown'}) |`);
    lines.push(`| Stop / target | ${match.paper.stop} / ${match.paper.target} | ${match.demo.stop} / ${match.demo.target} |`);
    lines.push(`| Exit fill | ${match.paper.exit} (${match.paper.exitReason ?? 'reason unknown'}) | ${match.demo.exitFill} (${match.demo.exitFillAt ?? 'time unknown'}) |`);
    lines.push(`| After fees, before funding (USDC) | — | ${match.demo.preFundingUSDC ?? 'unknown'} |`);
    lines.push(`| Net PnL (paper USD-equivalent / demo USDC) | ${match.paper.netUsdEquivalent ?? 'unknown'} | ${match.demo.netUSDC ?? 'unknown'} |`);
    lines.push(`| Normalized net return | ${fmt(match.paper.normalizedNetPct)}% | ${match.demo.normalizedNetPct === null ? 'unknown' : fmt(match.demo.normalizedNetPct) + '%'} |`);
    lines.push(`| Side-adjusted entry difference (demo − paper; positive adverse) | — | ${fmt(match.entryDifference, 4)} USD/BTC |`);
    lines.push(`| Side-adjusted exit difference (demo − paper; negative adverse) | — | ${fmt(match.exitDifference, 4)} USD/BTC |`);
    lines.push(`| Size | ${result.paperSizeBTC ?? 'unknown'} BTC model valuation | ${fmt(match.demo.impliedSizeBTC, 8)} BTC implied; ${match.demo.lastEntryFillContracts === null ? 'venue size absent' : `last entry fill (contracts): ${match.demo.lastEntryFillContracts}`} |`);
    lines.push(`| Fees / funding | ${match.paper.modelFees === null ? 'not derivable' : `${fmt(match.paper.modelFees, 9)} USD-eq modeled; no per-order paper fee fields`} | entry ${match.demo.entryFeeUSDC} + exit ${match.demo.exitFeeUSDC} USDC; funding ${match.demo.fundingUSDC ?? 'unknown'} USDC |`);
    lines.push(`| Trigger evidence | ${match.paper.exitReason ?? 'reason unknown'} | ${match.demo.exitTrigger ? `state ${match.demo.exitTrigger.state}; side ${match.demo.exitTrigger.actualSide || 'unknown'}; actualPx ${match.demo.exitTrigger.actualPx || 'unknown'}; time ${match.demo.exitTrigger.triggerTime || 'unknown'}; actualSz ${match.demo.exitTrigger.actualSz ?? 'unknown'}` : 'not recorded'} |`);
    lines.push('');
  }
  lines.push('## Unmatched closed signals', '');
  for (const frame of FRAMES) {
    const paper = result.unmatchedPaper.filter(item => item.frame === frame);
    const demo = result.unmatchedDemo.filter(item => item.frame === frame);
    for (const item of paper) lines.push(`- Paper only: ${item.frame} bar ${item.bar} ${item.side} — ${item.reason}.`);
    for (const item of demo) lines.push(`- Demo only: ${item.frame} bar ${item.bar} ${item.side} — ${item.reason}.`);
  }
  if (!result.unmatchedPaper.length && !result.unmatchedDemo.length) lines.push('None.');
  for (const item of result.ambiguous) {
    lines.push(`- Ambiguous ${item.side} record: ${item.frame} bar ${item.bar} ${item.direction}.`);
  }
  lines.push('', '## Evidence gaps', '');
  for (const item of result.missingEvidence) lines.push(`- ${item}`);
  lines.push('');
  return lines.join('\n');
}

async function main() {
  const path = process.argv[2];
  if (!path) throw new Error('Usage: node scripts/research/compare-okx-fib-report.mjs <fib-demo.json>');
  const report = JSON.parse(await readFile(path, 'utf8'));
  process.stdout.write(renderFibReconciliation(reconcileFibReport(report)) + '\n');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(error => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
