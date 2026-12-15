// Runs stage B of V4 on real data (paper only). Usage:
//   node research/run-v4-stage-b.mjs window          -> prints START/END for the Binance collector (or NONE)
//   BINANCE_STAGE_B=/tmp/b.json node research/run-v4-stage-b.mjs run OUT.json
import fs from 'node:fs';
import crypto from 'node:crypto';
import { completedDecisionMonths, dataWindow, evaluateStageB } from './v4-stage-b.js';

const UNIVERSE = 'research/persistent-cross-venue-funding-spread-v4-universe.json';
const PROTOCOL = 'research/persistent-cross-venue-funding-spread-v4-protocol.json';
const STAGE_A = 'research/persistent-cross-venue-funding-spread-v4-stage-a-result.json';
const now = process.env.NOW_MS ? Number(process.env.NOW_MS) : Date.now();
const u = JSON.parse(fs.readFileSync(UNIVERSE, 'utf8'));
const sha = crypto.createHash('sha256').update(fs.readFileSync(PROTOCOL)).digest('hex');
if (!u.complete || u.universe.length !== 8) throw new Error('Universe incomplete');
if (u.protocolSha256 !== sha) throw new Error('Protocol changed after the universe was resolved');
const stageA = JSON.parse(fs.readFileSync(STAGE_A, 'utf8'));
if (stageA.decision !== 'V4_PASS_PROSPECTIVE_PAPER_ONLY') throw new Error('Stage B requires a stage A pass');

const [mode, outFile] = process.argv.slice(2);
const months = completedDecisionMonths(now);
const win = dataWindow(months);
if (mode === 'window') {
  console.log(win ? `START=${win.startMonth} END=${win.endMonthExclusive}` : 'NONE');
  process.exit(0);
}

let dataset = {}, coverage = {};
if (win) {
  const { hlFunding, hlMarks } = await import('./v4-universe-resolve.mjs');
  const archive = JSON.parse(fs.readFileSync(process.env.BINANCE_STAGE_B, 'utf8'));
  for (const coin of u.universe) {
    const b = archive.assets[coin] || { binanceFunding: [], binanceMarks: [], missingMonths: ['ALL'] };
    dataset[coin] = { binanceFunding: b.binanceFunding, binanceMarks: b.binanceMarks,
      hyperliquidFunding: await hlFunding(coin, win.startMs, win.endMs), hyperliquidMarks: await hlMarks(coin, win.startMs, win.endMs) };
    coverage[coin] = { binanceMissingMonths: b.missingMonths, hlFunding: dataset[coin].hyperliquidFunding.length, hlMarks: dataset[coin].hyperliquidMarks.length };
  }
}
const result = evaluateStageB(dataset, u.universe, now);
const out = { id: 'PERSISTENT-CROSS-VENUE-FUNDING-SPREAD-V4-STAGE-B', mode: 'paper', orders: 0,
  generatedAt: new Date(now).toISOString(), protocolSha256: sha, universe: u.universe, coverage, ...result };
fs.writeFileSync(outFile || 'v4-stage-b.json', JSON.stringify(out, null, 2) + '\n');
console.log(JSON.stringify({ status: out.status, decisionMonths: out.decisionMonths, note: out.note,
  summary: out.summary && { net: out.summary.net, stressNet: out.summary.stressNet, fundingToCost: out.summary.fundingToCost,
    roundTrips: out.summary.roundTrips, maxDrawdownPct: out.summary.maxDrawdownPct }, stageBGate: out.stageBGate, decision: out.decision }, null, 1));
