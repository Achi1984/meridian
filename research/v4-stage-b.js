// Stage B (prospective paper) of PERSISTENT-CROSS-VENUE-FUNDING-SPREAD-V4.
// Same frozen engine, universe, rules and costs as stage A; only the dates are new.
// Paper only: no orders, no credentials, no venue writes.
import { runV4, monthRange } from './persistent-cross-venue-funding-spread-v4.js';

export const STAGE_B = Object.freeze({
  signalMonth: '2026-12', firstDecision: '2027-01', lastDecision: '2027-06',
  // Binance Vision publishes a monthly archive a few days after month end. A decision month is only
  // evaluated once it ended this many days ago; after that a missing archive is a real fail-closed month.
  archiveLagDays: 7,
  gate: Object.freeze({ stressNetPositive: true, fundingToCostMin: 1.5 })
});
const DAY = 86400000;
const monthEnd = k => { const [y, m] = k.split('-').map(Number); return Date.UTC(y, m, 1); };

// Decision months of stage B whose data are complete at `now` (ms).
export function completedDecisionMonths(now) {
  return monthRange(STAGE_B.firstDecision, STAGE_B.lastDecision)
    .filter(k => monthEnd(k) + STAGE_B.archiveLagDays * DAY <= now);
}

// Data window for collectors: signal month through the last completed decision month (end exclusive).
export function dataWindow(months) {
  if (!months.length) return null;
  const last = months.at(-1);
  return { startMonth: STAGE_B.signalMonth, endMonthExclusive: monthRange(last, last).map(k => {
    let [y, m] = k.split('-').map(Number); m++; if (m === 13) { y++; m = 1; } return `${y}-${String(m).padStart(2, '0')}`; })[0],
    startMs: Date.UTC(2026, 11, 1), endMs: monthEnd(last) - 1 };
}

export function evaluateStageB(dataset, universe, now) {
  const months = completedDecisionMonths(now);
  if (!months.length) {
    return { status: 'WAITING', decisionMonths: [], note: `First decision month ${STAGE_B.firstDecision} is evaluated from ` +
      new Date(monthEnd(STAGE_B.firstDecision) + STAGE_B.archiveLagDays * DAY).toISOString().slice(0, 10) + ' UTC.' };
  }
  const final = months.length === monthRange(STAGE_B.firstDecision, STAGE_B.lastDecision).length;
  const r = runV4(dataset, universe, months);
  const s = r.summary, reasons = [];
  if (!(s.stressNet > 0)) reasons.push('STRESS_NET_NOT_POSITIVE');
  if (!(s.fundingToCost >= STAGE_B.gate.fundingToCostMin)) reasons.push('FUNDING_TO_COST_LT_1.5');
  return {
    status: final ? 'FINAL' : 'INTERIM',
    // Interim runs close open positions at the last mark and charge exit costs (the engine's END_OF_STAGE rule),
    // so interim numbers are conservative "if closed now" values, not a decision.
    decisionMonths: months, summary: s, perAsset: r.perAsset, monthly: r.monthly,
    stageBGate: { pass: reasons.length === 0, reasons, binding: final },
    decision: final ? (reasons.length ? 'V4_STAGE_B_FAIL' : 'V4_STAGE_B_PASS_PAPER_ONLY') : 'PENDING',
    liveTrading: 'NOT_AUTHORIZED'
  };
}
