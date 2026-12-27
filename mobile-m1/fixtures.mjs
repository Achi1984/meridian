// Offline-Datenvertrag für die Meridian-Mobile-Entwürfe (nur Demo-Daten, keine Live-Zugriffe).
// Grundsatz: Fehlende oder unbrauchbare Werte bleiben null und werden nie durch 0 oder Schätzungen ersetzt.

export const STATES = Object.freeze(['normal', 'stale', 'offline', 'missing']);
export const STALE_AFTER_MS = 15 * 60 * 1000;
export const NOW = '2026-12-27T10:00:00Z';

const BASE = Object.freeze({
  mode: 'demo',
  currency: 'USD',
  accounts: [
    { id: 'D2', name: 'D2 Demo', equity: 10250.4, pnlDay: 42.1, pnlTotal: 250.4, openPositions: 2 },
    { id: 'Aurum', name: 'Aurum Demo', equity: 9980.0, pnlDay: -12.5, pnlTotal: -20.0, openPositions: 1 },
    { id: 'MT', name: 'MT Demo', equity: 10010.7, pnlDay: 3.2, pnlTotal: 10.7, openPositions: 3 },
  ],
});

const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
const num = (v) => (isNum(v) ? v : null);

export function buildFixture(state, { now = NOW } = {}) {
  if (!STATES.includes(state)) throw new Error(`Unbekannter Zustand: ${state}`);
  const nowMs = Date.parse(now);
  const ageMs = state === 'stale' ? 2 * 60 * 60 * 1000 : state === 'normal' ? 60 * 1000 : null;
  const asOf = ageMs === null ? null : new Date(nowMs - ageMs).toISOString();
  let accounts = BASE.accounts.map((a) => ({ ...a }));
  if (state === 'missing') {
    accounts = accounts.map((a, i) => (i === 0 ? { ...a, pnlDay: null, pnlTotal: null } : i === 1 ? { ...a, equity: null, pnlDay: null, pnlTotal: null, openPositions: null } : a));
    return { state, mode: BASE.mode, currency: BASE.currency, asOf: new Date(nowMs - 60 * 1000).toISOString(), accounts };
  }
  if (state === 'offline') {
    // Keine Daten vorhanden: alle Werte unbekannt, nichts wird fortgeschrieben.
    accounts = accounts.map((a) => ({ id: a.id, name: a.name, equity: null, pnlDay: null, pnlTotal: null, openPositions: null }));
  }
  return { state, mode: BASE.mode, currency: BASE.currency, asOf, accounts };
}

export function fixtureSet(opts) {
  return Object.fromEntries(STATES.map((s) => [s, buildFixture(s, opts)]));
}

// Leitet die Anzeige ab. Gewinn/Verlust nur bei belegtem, nicht veraltetem Wert.
export function describe(fixture, { now = NOW } = {}) {
  const asOfMs = fixture.asOf ? Date.parse(fixture.asOf) : NaN;
  const ageMs = Number.isNaN(asOfMs) ? null : Date.parse(now) - asOfMs;
  let state = fixture.state;
  if (fixture.state === 'normal' && (ageMs === null || ageMs > STALE_AFTER_MS)) state = ageMs === null ? 'offline' : 'stale';
  const live = state === 'normal';
  const accounts = fixture.accounts.map((a) => {
    const pnlDay = num(a.pnlDay);
    const pnlTotal = num(a.pnlTotal);
    return {
      id: a.id,
      name: a.name,
      equity: num(a.equity),
      pnlDay: live ? pnlDay : null,
      pnlTotal: live ? pnlTotal : null,
      lastKnownPnlDay: !live && state !== 'offline' ? pnlDay : null,
      openPositions: num(a.openPositions),
      incomplete: [a.equity, a.pnlDay, a.pnlTotal, a.openPositions].some((v) => !isNum(v)),
    };
  });
  const totals = (key) => (live && accounts.every((a) => a[key] !== null) ? accounts.reduce((s, a) => s + a[key], 0) : null);
  return {
    state,
    banner: { normal: null, stale: 'Daten veraltet', offline: 'Offline – keine Daten', missing: 'Werte fehlen' }[state],
    ageMs,
    accounts,
    totalPnlDay: totals('pnlDay'),
    totalPnlTotal: totals('pnlTotal'),
  };
}
