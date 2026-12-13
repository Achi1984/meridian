// Stage A of PERSISTENT-CROSS-VENUE-FUNDING-SPREAD-V4 on the universe committed before this run.
import fs from 'node:fs';
import crypto from 'node:crypto';
import { runV4, monthRange } from './persistent-cross-venue-funding-spread-v4.js';
import { hlFunding, hlMarks } from './v4-universe-resolve.mjs';

const UNIVERSE = 'research/persistent-cross-venue-funding-spread-v4-universe.json';
const PROTOCOL = 'research/persistent-cross-venue-funding-spread-v4-protocol.json';
const u = JSON.parse(fs.readFileSync(UNIVERSE, 'utf8'));
const sha = crypto.createHash('sha256').update(fs.readFileSync(PROTOCOL)).digest('hex');
if (!u.complete || u.universe.length !== 8) throw new Error('Universe incomplete');
if (u.protocolSha256 !== sha) throw new Error('Protocol changed after the universe was resolved');

const START = Date.UTC(2024, 8, 1), END = Date.UTC(2026, 11, 1) - 1;   // signal month 2024-09 .. last decision month 2026-11
const archive = JSON.parse(fs.readFileSync(process.env.BINANCE_STAGE_A, 'utf8'));
const dataset = {}, coverage = {};
for (const coin of u.universe) {
  const b = archive.assets[coin];
  dataset[coin] = { binanceFunding: b.binanceFunding, binanceMarks: b.binanceMarks,
                    hyperliquidFunding: await hlFunding(coin, START, END), hyperliquidMarks: await hlMarks(coin, START, END) };
  coverage[coin] = { binanceMissingMonths: b.missingMonths, hlFunding: dataset[coin].hyperliquidFunding.length, hlMarks: dataset[coin].hyperliquidMarks.length };
  console.log(coin, JSON.stringify(coverage[coin]));
}
const result = runV4(dataset, u.universe, monthRange('2024-10', '2026-11'));
const out = { id: 'PERSISTENT-CROSS-VENUE-FUNDING-SPREAD-V4-STAGE-A', generatedAt: new Date().toISOString(),
              protocolSha256: sha, universe: u.universe, coverage, ...result };
fs.mkdirSync('research/results', { recursive: true });
fs.writeFileSync('research/results/v4-stage-a.json', JSON.stringify(out, null, 2) + '\n');
console.log(JSON.stringify({ summary: result.summary, gate: result.gate, decision: result.decision,
  perAsset: result.perAsset.map(p => ({ asset: p.asset, active: p.activeMonths, trips: p.trips.length, funding: p.funding, basis: p.basis, costs: p.costs, net: p.net, stressNet: p.stressNet, failed: p.failedMonths })) }, null, 1));
