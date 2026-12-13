// Plausibility cross-check for the V4 holding logic on ALREADY USED V1 data only.
// It replays V1's monthly cycles as one continuous position per asset: costs only
// on real opens/closes, entry when the previous month's differential >= 0.78 %,
// hold while it stays > 0. This is not the V4 test (that runs on an untouched
// universe); it only shows whether the cost argument holds on data that is spent.

const ENTRY_THRESHOLD = 0.0078;
const ROUND_TRIP_BPS = 32;      // 4 fills x (5 fee + 3 slippage)
const STRESS_ROUND_TRIP_BPS = 52;
const NOTIONAL = 10000;
const CAPITAL = 20000;

// V1 funding is +HL short / -Binance long on fixed $10k, so differential = fundingUsd / notional.
export function differential(cycle) {
  return cycle.pnl.fundingUsd / NOTIONAL;
}

export function replayAsset(cycles, months) {
  // cycles: valid V1 cycles of one asset; months: every month key in the interval, ascending.
  const byMonth = new Map(cycles.map(c => [c.month, c]));
  let open = false, prev = null, funding = 0, basis = 0, roundTrips = 0, activeMonths = 0;
  const monthly = [];
  for (const m of months) {
    const c = byMonth.get(m);
    let pnl = 0;
    if (!c) {                       // fail closed: a missing month closes an open position
      if (open) { open = false; roundTrips++; }
      prev = null;
      monthly.push({ month: m, active: false, pnl: 0 });
      continue;
    }
    const d = prev;                 // decision uses the previous month only
    const wasOpen = open;
    if (!open && d !== null && d >= ENTRY_THRESHOLD) open = true;
    else if (open && d !== null && d <= 0) { open = false; roundTrips++; }
    else if (open && d === null) { open = false; roundTrips++; }
    if (open) {
      funding += c.pnl.fundingUsd; basis += c.pnl.basisUsd; activeMonths++;
      pnl = c.pnl.fundingUsd + c.pnl.basisUsd;
    }
    monthly.push({ month: m, active: open, opened: open && !wasOpen, pnl });
    prev = differential(c);
  }
  if (open) roundTrips++;           // forced close at the end
  const costs = roundTrips * NOTIONAL * ROUND_TRIP_BPS / 10000;
  const stressCosts = roundTrips * NOTIONAL * STRESS_ROUND_TRIP_BPS / 10000;
  return { activeMonths, roundTrips, funding, basis, costs, stressCosts,
           net: funding + basis - costs, stressNet: funding + basis - stressCosts, monthly };
}

export function crosscheck(v1Result) {
  const months = [...new Set(v1Result.periods.map(p => p.month))].sort();
  const assets = v1Result.assets.map(asset => ({
    asset,
    v1: v1Result.byAsset.find(x => x.asset === asset),
    v4: replayAsset(v1Result.cycles.filter(c => c.asset === asset), months)
  }));
  const total = k => assets.reduce((s, a) => s + a.v4[k], 0);
  const v1Net = assets.reduce((s, a) => s + a.v1.netPnl, 0);
  return {
    note: 'Plausibility only. Uses spent V1 data; not V4 evidence.',
    months: months.length,
    perAsset: assets.map(a => ({
      asset: a.asset,
      v1: { cycles: a.v1.cycles, net: a.v1.netPnl, costs: a.v1.costs },
      v4: { activeMonths: a.v4.activeMonths, roundTrips: a.v4.roundTrips, funding: a.v4.funding,
            basis: a.v4.basis, costs: a.v4.costs, net: a.v4.net, stressNet: a.v4.stressNet }
    })),
    totals: { v1Net, v4Net: total('net'), v4StressNet: total('stressNet'), v4Funding: total('funding'),
              v4Costs: total('costs'), v4ActiveMonths: total('activeMonths'),
              v4FundingToCost: total('costs') > 0 ? total('funding') / total('costs') : null,
              v4ReturnOnReservedCapitalPct: total('net') / (CAPITAL * assets.length) * 100 }
  };
}
