// V4 universe resolver. Step "hl": write Hyperliquid coin names. Step "resolve": walk the
// 2024-08 volume ranking and keep the first 8 coins whose 2024-08 asset-month passes the
// frozen V1 data gate on both venues. Uses only data through 2024-08-31. No PnL is read.
import fs from 'node:fs';
import crypto from 'node:crypto';
import { runCrossVenueFundingSpreadV1 } from './cross-venue-funding-spread-v1.js';
import { alignHyperliquidFunding } from './persistent-cross-venue-funding-spread-v4.js';

const AUG_START = Date.UTC(2024, 7, 1), AUG_END = Date.UTC(2024, 8, 1) - 1;
const COUNT = 8;
const sleep = ms => new Promise(r => setTimeout(r, ms));

export async function info(body) {
  for (let a = 0; a < 6; a++) {
    const r = await fetch('https://api.hyperliquid.xyz/info', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
    if (r.ok) return r.json();
    if (r.status !== 429) throw new Error('HTTP ' + r.status);
    await sleep(10000 * (a + 1));
  }
  throw new Error('Hyperliquid rate limit');
}

export async function hlFunding(coin, start, end) {
  const out = []; let cursor = start, guard = 0;
  while (cursor <= end && guard++ < 400) {
    const rows = await info({ type: 'fundingHistory', coin, startTime: cursor, endTime: end });
    if (!Array.isArray(rows) || !rows.length) break;
    out.push(...rows);
    const last = Math.max(...rows.map(x => Number(x.time)));
    if (!(last >= cursor)) break;
    cursor = last + 1;
    if (rows.length < 500) break;
    await sleep(1500);
  }
  return out;
}

export async function hlMarks(coin, start, end) {
  const rows = await info({ type: 'candleSnapshot', req: { coin, interval: '8h', startTime: start, endTime: end } });
  if (!Array.isArray(rows)) throw new Error('Invalid Hyperliquid candles ' + coin);
  return rows;
}

const step = process.argv[2];
if (step === 'hl') {
  const meta = await info({ type: 'meta' });
  fs.writeFileSync(process.env.HL_COINS, JSON.stringify(meta.universe.map(x => x.name)));
  console.log('hyperliquid coins', meta.universe.length);
} else if (step === 'resolve') {
  const ranked = JSON.parse(fs.readFileSync(process.env.RANKED, 'utf8'));
  const archive = JSON.parse(fs.readFileSync(process.env.BINANCE_AUG, 'utf8'));
  const universe = [], checked = [];
  for (const { rank, coin, quoteVolume2024_08 } of ranked.ranked) {
    if (universe.length === COUNT) break;
    const b = archive.assets[coin];
    if (!b) { checked.push({ rank, coin, pass: false, reasons: ['NOT_COLLECTED'] }); continue; }
    const data = { binanceFunding: b.binanceFunding, binanceMarks: b.binanceMarks,
                   hyperliquidFunding: alignHyperliquidFunding(await hlFunding(coin, AUG_START, AUG_END)), hyperliquidMarks: await hlMarks(coin, AUG_START, AUG_END) };
    const r = runCrossVenueFundingSpreadV1({ [coin]: data }, { assets: [coin] });
    const aug = [...r.cycles, ...r.rejected].find(c => c.month === '2024-08');
    const pass = Boolean(aug && aug.valid);
    checked.push({ rank, coin, quoteVolume2024_08, pass, reasons: pass ? [] : (aug ? aug.reasons : ['NO_2024_08_ROWS']) });
    if (pass) universe.push(coin);
    await sleep(2000);
  }
  const protocol = fs.readFileSync('research/persistent-cross-venue-funding-spread-v4-protocol.json');
  const out = { id: 'PERSISTENT-CROSS-VENUE-FUNDING-SPREAD-V4-UNIVERSE', resolvedAt: new Date().toISOString(),
                dataThrough: '2024-08-31T23:59:59Z', protocolSha256: crypto.createHash('sha256').update(protocol).digest('hex'),
                universe, complete: universe.length === COUNT, checked,
                rankingSummary: { binanceSymbolsListed: ranked.binanceSymbolsListed, hyperliquidCoins: ranked.hyperliquidCoins,
                                  candidates: ranked.candidates, noAugustVolume: ranked.noAugustVolume } };
  fs.writeFileSync(process.env.UNIVERSE_OUT, JSON.stringify(out, null, 2) + '\n');
  console.log(JSON.stringify({ universe, checked: checked.map(c => `${c.rank}:${c.coin}:${c.pass ? 'PASS' : c.reasons.join('|')}`) }, null, 1));
}
