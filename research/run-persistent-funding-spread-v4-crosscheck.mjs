// Runs V1's frozen monthly engine on the SPENT V1 assets, then replays the V4 holding logic.
import fs from 'node:fs';
import path from 'node:path';
import { runCrossVenueFundingSpreadV1 } from './cross-venue-funding-spread-v1.js';
import { crosscheck } from './persistent-funding-spread-v4-crosscheck.js';

const START = Date.UTC(2023, 0, 1), END = Date.UTC(2026, 8, 1);
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function info(body) {
  for (let a = 0; a < 6; a++) {
    const r = await fetch('https://api.hyperliquid.xyz/info', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
    if (r.ok) return r.json();
    if (r.status !== 429) throw new Error('HTTP ' + r.status);
    await sleep(10000 * (a + 1));
  }
  throw new Error('Hyperliquid rate limit');
}
async function funding(coin) {
  const out = []; let cursor = START, guard = 0;
  while (cursor <= END && guard++ < 300) {
    const rows = await info({ type: 'fundingHistory', coin, startTime: cursor, endTime: END });
    if (!Array.isArray(rows) || !rows.length) break;
    out.push(...rows);
    const last = Math.max(...rows.map(x => Number(x.time)));
    if (!(last >= cursor)) break;
    cursor = last + 1;
    if (rows.length < 500) break;
    await sleep(2400);
  }
  return out;
}
const sets = [['/tmp/meridian-cross-venue-binance.json', ['BTC', 'ETH', 'SOL']],
              ['/tmp/meridian-cross-venue-binance-transfer.json', ['DOGE', 'XRP', 'LINK', 'AVAX']]];
const report = {};
for (const [file, assets] of sets) {
  const archive = JSON.parse(fs.readFileSync(file, 'utf8'));
  const dataset = {};
  for (const a of assets) {
    const b = archive.assets[a];
    const hm = await info({ type: 'candleSnapshot', req: { coin: a, interval: '8h', startTime: START, endTime: END } });
    dataset[a] = { binanceFunding: b.binanceFunding, binanceMarks: b.binanceMarks, hyperliquidFunding: await funding(a), hyperliquidMarks: hm };
    await sleep(3000);
  }
  const v1 = runCrossVenueFundingSpreadV1(dataset, { assets });
  report[assets.join('/')] = { v1Summary: { net: v1.summary.totalNetPnl, funding: v1.summary.totalFundingPnl, costs: v1.summary.totalCosts, cycles: v1.cycles.length }, crosscheck: crosscheck(v1) };
}
fs.mkdirSync('research/results', { recursive: true });
fs.writeFileSync(path.join('research/results', 'v4-crosscheck.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, (k, v) => (k === 'monthly' ? undefined : v), 2));
