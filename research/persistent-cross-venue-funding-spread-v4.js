// PERSISTENT-CROSS-VENUE-FUNDING-SPREAD-V4 engine (see the preregistration of the same name).
// Data gate and per-month boundary marks come unchanged from the frozen V1 engine.
import { runCrossVenueFundingSpreadV1, normalizeFunding, normalizeMarks } from './cross-venue-funding-spread-v1.js';

export const V4 = Object.freeze({
  entryThreshold: 0.0078,
  notionalPerLeg: 10000,
  capitalPerSlot: 20000,
  bpsPerFill: 8,          // 5 fee + 3 slippage
  stressBpsPerFill: 13,   // + 5
  gate: Object.freeze({ activeAssetMonthsMin: 40, assetsEverActiveMin: 5, profitFactorMin: 1.15, fundingToCostMin: 2,
                        maxDrawdownPct: 5, positiveWindowsMin: 4, windows: 5, activeAssetsPositiveShareMin: 0.75,
                        maxPositiveConcentration: 0.5 })
});
const MARK_BAR = 8 * 3600000;

// Amendment 1 (before any V4 PnL): Hyperliquid settlement timestamps carry millisecond jitter
// (e.g. 1722470400097). Align them to the settlement hour before the frozen gap check, so an
// exactly-2h gap is measured as 2h, not 2.00002h. Rates are unchanged.
export function alignHyperliquidFunding(rows) {
  return (rows || []).map(x => ({ ...x, time: Math.floor(Number(x.time) / 3600000) * 3600000 }));
}
const sum = a => a.reduce((s, x) => s + x, 0);

export function monthRange(first, lastInclusive) {
  const out = []; let [y, m] = first.split('-').map(Number);
  const [ly, lm] = lastInclusive.split('-').map(Number);
  while (y < ly || (y === ly && m <= lm)) { out.push(`${y}-${String(m).padStart(2, '0')}`); m++; if (m === 13) { y++; m = 1; } }
  return out;
}
const prevMonth = k => { let [y, m] = k.split('-').map(Number); m--; if (!m) { y--; m = 12; } return `${y}-${String(m).padStart(2, '0')}`; };

// Mark of the last 8h bar that had fully closed at time t (no look-ahead into a forming bar).
function markAt(marks, t) {
  let lo = 0, hi = marks.length - 1, best = null;
  while (lo <= hi) { const mid = (lo + hi) >> 1; if (marks[mid].time + MARK_BAR <= t) { best = marks[mid]; lo = mid + 1; } else hi = mid - 1; }
  return best ? best.close : null;
}

function legCost(bps) { return 2 * V4.notionalPerLeg * bps / 10000; } // two fills (one per leg) per open or close

export function simulateAsset(asset, raw, months) {
  const data = { ...raw, hyperliquidFunding: alignHyperliquidFunding(raw.hyperliquidFunding) };
  const v1 = runCrossVenueFundingSpreadV1({ [asset]: data }, { assets: [asset] });
  const cyc = new Map(v1.cycles.map(c => [c.month, c]));
  const bf = normalizeFunding(data.binanceFunding), hf = normalizeFunding(data.hyperliquidFunding);
  const bm = normalizeMarks(data.binanceMarks), hm = normalizeMarks(data.hyperliquidMarks);
  let pos = null, realized = 0, realizedStress = 0;
  const trips = [], monthly = [];

  const accrue = (from, to) => {
    let f = 0;
    for (const x of hf) if (x.time > from && x.time <= to) { const m = markAt(hm, x.time); if (m === null) return null; f += pos.qH * x.rate * m; }
    for (const x of bf) if (x.time > from && x.time <= to) { const m = markAt(bm, x.time); if (m === null) return null; f -= pos.qB * x.rate * m; }
    return f;
  };
  const close = (t, bPx, hPx, reason) => {
    const f = accrue(pos.accruedTo, t); pos.funding += f ?? 0; pos.fundingGap ||= f === null;
    const basis = pos.qB * (bPx - pos.bPx) + pos.qH * (pos.hPx - hPx);
    const costs = 2 * legCost(V4.bpsPerFill), stressCosts = 2 * legCost(V4.stressBpsPerFill);
    const net = pos.funding + basis - costs;
    trips.push({ asset, openMonth: pos.month, closeTime: t, reason, funding: pos.funding, basis, costs, net,
                 stressNet: pos.funding + basis - stressCosts, fundingGap: pos.fundingGap });
    realized += net; realizedStress += pos.funding + basis - stressCosts; pos = null;
  };

  for (const m of months) {
    const c = cyc.get(m), p = cyc.get(prevMonth(m));
    const d = p ? p.pnl.fundingUsd / V4.notionalPerLeg : null;
    let opened = false, active = false;
    if (pos) {
      if (!c) close(pos.accruedTo, pos.lastB, pos.lastH, 'DATA_FAIL_CLOSED');
      else if (d === null || d <= 0) close(c.entry, c.marks.binanceEntry, c.marks.hyperliquidEntry, d === null ? 'SIGNAL_MONTH_INVALID' : 'DIFFERENTIAL_NOT_POSITIVE');
    }
    if (!pos && c && d !== null && d >= V4.entryThreshold) {
      pos = { month: m, bPx: c.marks.binanceEntry, hPx: c.marks.hyperliquidEntry, qB: V4.notionalPerLeg / c.marks.binanceEntry,
              qH: V4.notionalPerLeg / c.marks.hyperliquidEntry, funding: -0, accruedTo: c.entry, fundingGap: false };
      opened = true;
    }
    if (pos) {
      const f = accrue(pos.accruedTo, c.exit); pos.funding += f ?? 0; pos.fundingGap ||= f === null;
      pos.accruedTo = c.exit; pos.lastB = c.marks.binanceExit; pos.lastH = c.marks.hyperliquidExit; active = true;
    }
    // Marked equity: realized (incl. both costs of closed trips) + open position at month-end marks minus its entry costs.
    const open = pos ? pos.funding + pos.qB * (pos.lastB - pos.bPx) + pos.qH * (pos.hPx - pos.lastH) - legCost(V4.bpsPerFill) : 0;
    monthly.push({ month: m, valid: Boolean(c), differentialPrev: d, opened, active, marked: realized + open });
  }
  if (pos) close(pos.accruedTo, pos.lastB, pos.lastH, 'END_OF_STAGE');
  monthly[monthly.length - 1].marked = realized;
  return { asset, trips, monthly, net: realized, stressNet: realizedStress,
           funding: sum(trips.map(t => t.funding)), basis: sum(trips.map(t => t.basis)), costs: sum(trips.map(t => t.costs)),
           activeMonths: monthly.filter(x => x.active).length, failedMonths: monthly.filter(x => !x.valid).map(x => x.month) };
}

export function runV4(dataset, assets, months) {
  const per = assets.map(a => simulateAsset(a, dataset[a], months));
  const capital = V4.capitalPerSlot * assets.length;
  const equity = months.map((_, i) => capital + sum(per.map(p => p.monthly[i].marked)));
  let peak = capital, maxDd = 0;
  for (const e of equity) { peak = Math.max(peak, e); maxDd = Math.max(maxDd, (peak - e) / peak * 100); }
  const pnlByMonth = equity.map((e, i) => e - (i ? equity[i - 1] : capital));
  const w = V4.gate.windows, windows = [];
  for (let i = 0; i < w; i++) {
    const a = Math.round(i * months.length / w), b = Math.round((i + 1) * months.length / w);
    windows.push({ from: months[a], to: months[b - 1], pnl: sum(pnlByMonth.slice(a, b)) });
  }
  const trips = per.flatMap(p => p.trips);
  const gains = sum(trips.filter(t => t.net > 0).map(t => t.net)), losses = -sum(trips.filter(t => t.net < 0).map(t => t.net));
  const net = sum(per.map(p => p.net)), funding = sum(per.map(p => p.funding)), costs = sum(per.map(p => p.costs));
  const active = per.filter(p => p.activeMonths > 0), positive = active.filter(p => p.net > 0);
  const posTotal = sum(positive.map(p => p.net));
  const concentration = posTotal > 0 ? Math.max(...positive.map(p => p.net / posTotal)) : 0;
  const summary = { assets, months: months.length, capital, net, returnPct: net / capital * 100,
    stressNet: sum(per.map(p => p.stressNet)), funding, basis: sum(per.map(p => p.basis)), costs,
    fundingToCost: costs > 0 ? funding / costs : null, profitFactor: losses > 0 ? gains / losses : (gains > 0 ? Infinity : 0),
    maxDrawdownPct: maxDd, roundTrips: trips.length, activeAssetMonths: sum(per.map(p => p.activeMonths)),
    assetsEverActive: active.length, activeAssetsPositiveShare: active.length ? positive.length / active.length : 0,
    positiveConcentration: concentration, positiveWindows: windows.filter(x => x.pnl > 0).length, windows,
    fundingGapTrips: trips.filter(t => t.fundingGap).length };
  const g = V4.gate, reasons = [];
  if (summary.activeAssetMonths < g.activeAssetMonthsMin) reasons.push('ACTIVE_ASSET_MONTHS_LT_' + g.activeAssetMonthsMin);
  if (summary.assetsEverActive < g.assetsEverActiveMin) reasons.push('ASSETS_EVER_ACTIVE_LT_' + g.assetsEverActiveMin);
  if (!(net > 0)) reasons.push('NET_NOT_POSITIVE');
  if (!(summary.profitFactor >= g.profitFactorMin)) reasons.push('PF_LT_' + g.profitFactorMin);
  if (!(summary.stressNet > 0)) reasons.push('STRESS_NET_NOT_POSITIVE');
  if (!(summary.fundingToCost >= g.fundingToCostMin)) reasons.push('FUNDING_TO_COST_LT_' + g.fundingToCostMin);
  if (maxDd > g.maxDrawdownPct) reasons.push('DD_GT_' + g.maxDrawdownPct);
  if (summary.positiveWindows < g.positiveWindowsMin) reasons.push('POSITIVE_WINDOWS_LT_' + g.positiveWindowsMin);
  if (summary.activeAssetsPositiveShare < g.activeAssetsPositiveShareMin) reasons.push('ACTIVE_ASSETS_POSITIVE_SHARE_LT_' + g.activeAssetsPositiveShareMin);
  if (concentration > g.maxPositiveConcentration) reasons.push('CONCENTRATION_GT_' + g.maxPositiveConcentration);
  return { summary, perAsset: per.map(({ monthly, ...rest }) => rest), monthly: per.map(p => ({ asset: p.asset, monthly: p.monthly })),
           gate: { pass: reasons.length === 0, reasons }, decision: reasons.length ? 'V4_FAIL_RESEARCH_STOP' : 'V4_PASS_PROSPECTIVE_PAPER_ONLY' };
}
