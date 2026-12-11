import { appendFileSync } from 'node:fs';
import { setTimeout as sleep } from 'node:timers/promises';

const USDT = 'Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB';
const stake = 100_000_000; // USDT base units
const networkCost = 10_000; // Paper assumption per swap, in USDT base units.
const now = () => Date.now();
const iso = t => new Date(t).toISOString();
const log = (type, fields = {}) => appendFileSync('graduated.jsonl',
  JSON.stringify({ type, at: iso(now()), ...fields }) + '\n');

async function get(url) {
  const response = await fetch(url, { signal: AbortSignal.timeout(6000) });
  if (!response.ok) throw Error('HTTP ' + response.status);
  return response.json();
}
async function quote(inputMint, outputMint, amount) {
  const params = new URLSearchParams({ inputMint, outputMint, amount: String(amount), slippageBps: '50' });
  const q = await get('https://api.jup.ag/swap/v1/quote?' + params);
  if (q.inputMint !== inputMint || q.outputMint !== outputMint || q.inAmount !== String(amount)
      || !q.routePlan?.length || !q.contextSlot || !/^[1-9]\d*$/.test(q.otherAmountThreshold))
    throw Error('No valid exact-size quote');
  return { at: now(), slot: q.contextSlot, input: q.inAmount, expected: q.outAmount,
    minimum: q.otherAmountThreshold, pools: q.routePlan.map(x => x.swapInfo.ammKey) };
}
const records = new Map();
const pending = new Map();
const start = now();
const end = (Math.floor(start / 3600000) + 1) * 3600000;
const cohort = end - 3600000;
log('start', { cohort: iso(cohort), observationFrom: iso(start), until: iso(end),
  stakeMicroUSDT: stake, networkCostPerSwapMicroUSDT: networkCost, slippageBps: 50 });

function candidate(mint, source, signature) {
  if (now() >= end) return;
  if (!/^[1-9A-HJ-NP-Za-km-z]{32,44}$/.test(mint) || pending.has(mint) || records.has(mint)) return;
  pending.set(mint, { mint, source, signature, seen: now(), next: 0 });
}
async function identify(item) {
  const data = await get('https://api.jup.ag/tokens/v2/search?query=' + item.mint);
  const t = data.find(x => x.id === item.mint);
  const migration = Date.parse(t?.graduatedAt);
  if (!t?.graduatedPool || !Number.isFinite(migration)) return;
  pending.delete(item.mint);
  if (migration < cohort || migration >= end || migration > now()) return;
  const r = { mint: item.mint, pool: t.graduatedPool, symbol: t.symbol, migration,
    observedAt: item.seen, source: item.source, signature: item.signature, arms: {} };
  records.set(r.mint, r);
  log('migration', r);
}
let stream;
function connect() {
  stream = new WebSocket('wss://pumpportal.fun/api/data');
  stream.onopen = () => { stream.send(JSON.stringify({ method: 'subscribeMigration' })); log('streamOpen'); };
  stream.onmessage = ({ data }) => {
    try { const e = JSON.parse(data); if (e.mint) candidate(e.mint, 'pumpportal', e.signature); }
    catch (e) { log('streamDataError', { error: String(e) }); }
  };
  stream.onerror = () => log('streamError');
  stream.onclose = () => { log('streamClosed'); if (now() < end) setTimeout(connect, 5000); };
}
async function discover() {
  const j = await get('https://api.geckoterminal.com/api/v2/networks/solana/new_pools');
  for (const p of j.data) {
    if (p.relationships.dex.data.id !== 'pumpswap') continue;
    candidate(p.relationships.base_token.data.id.replace(/^solana_/, ''), 'geckoterminal');
  }
}
async function attempt(r, label, side, due, deadline) {
  let a = r.arms[label] ??= {};
  if (now() > deadline) {
    a[side+'Missed'] = true;
    log('missed', { mint: r.mint, label, side, due, lastError: a.lastError });
    return;
  }
  try {
    const q = side === 'buy' ? await quote(USDT,r.mint,stake) : await quote(r.mint,USDT,a.buy.minimum);
    if (q.at > deadline) throw Error('Quote received after deadline');
    a[side] = q;
    log(side, { mint: r.mint, label, due, quote: q,
      ...(side === 'sell' ? { netMicroUSDT: Number(q.minimum) - stake - 2*networkCost } : {}) });
  } catch (e) { a.lastError = String(e); }
}
async function evaluate(r) {
  const exit = r.migration + 1800000;
  const a = r.arms.first ??= {};
  if (!a.buy && !a.buyMissed)
    await attempt(r,'first','buy',r.observedAt,exit-1);
  const b = r.arms.plus5 ??= {};
  if (a.buy && !b.buy && !b.buyMissed && now() >= a.buy.at + 300000)
    await attempt(r,'plus5','buy',a.buy.at+300000,Math.min(exit-1,a.buy.at+320000));
  if (now() < exit) return;
  await Promise.all(Object.entries(r.arms).map(async ([label, arm]) => {
    if (arm.buy && !arm.sell && !arm.sellMissed) await attempt(r,label,'sell',exit,exit+20000);
  }));
  if (!r.done && Object.values(r.arms).every(arm => !arm.buy || arm.sell || arm.sellMissed)) {
    r.done = true;
    const paired = a.sell && b.sell && Math.abs(a.sell.at-b.sell.at)<=5000;
    log('result', { mint:r.mint, pool:r.pool, targetExit:exit, arms:r.arms,
      paired:Boolean(paired), differencePlus5MinusFirstMicroUSDT:paired ? Number(b.sell.minimum)-Number(a.sell.minimum) : null });
  }
}
const busy = new Set();
function launch(key, task) {
  if (busy.has(key)) return;
  busy.add(key);
  task().catch(e=>log('error',{key,error:String(e)})).finally(()=>busy.delete(key));
}
connect();
let nextDiscovery = 0;
while (now() < end + 1825000) {
  if (now() < end && now() >= nextDiscovery) {
    nextDiscovery = now()+30000;
    launch('discovery', discover);
  }
  for (const item of pending.values()) {
    if (now()-item.seen > 180000 || now()>end+20000) {
      pending.delete(item.mint); log('unverified',{...item}); continue;
    }
    if (now() >= item.next && !busy.has(item)) {
      item.next=now()+12000;
      launch(item,()=>identify(item));
    }
  }
  for (const r of records.values()) if (!r.done) launch(r.mint,()=>evaluate(r));
  if (now()>=end && !pending.size && !busy.size && [...records.values()].every(r=>r.done)) break;
  await sleep(2000);
}
stream?.close();
log('end',{ migrations:records.size });
