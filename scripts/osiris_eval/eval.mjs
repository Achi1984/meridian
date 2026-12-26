// Offline-Auswertung zeitversetzter OS01/OS02-Beobachtungen (Node 20, keine Abhängigkeiten).
// Eingabe: JSONL mit symbol, at (Empfang UTC ms), OS01, OS02 (boolean|null), price (optional).
// Keine Interpolation, keine Performancebehauptung: Es wird nur gezählt und gerechnet.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export const HORIZONS_H = [1, 4, 12];
export const FLAGS = ['OS01', 'OS02'];
export const WINDOW_MS = 5 * 60 * 1000;
export const HOUR_MS = 3600 * 1000;
// Ab diesem Zeitpunkt (2027-01-01 UTC) ist gesperrt: Beobachtungen und Ziele dort werden nicht ausgewertet.
export const LOCK_FROM_MS = Date.UTC(2027, 0, 1);

export function parseJsonl(text) {
  const rows = [];
  const invalid = [];
  text.split(/\r?\n/).forEach((line, i) => {
    if (!line.trim()) return;
    let o;
    try { o = JSON.parse(line); } catch { invalid.push({ line: i + 1, reason: 'kein JSON' }); return; }
    if (o === null || typeof o !== 'object' || typeof o.symbol !== 'string' || !o.symbol ||
        !Number.isSafeInteger(o.at) || o.at < 0) {
      invalid.push({ line: i + 1, reason: 'symbol/at ungültig' }); return;
    }
    const flags = {};
    for (const f of FLAGS) {
      const v = o[f];
      if (v === undefined || v === null) flags[f] = null;
      else if (typeof v === 'boolean') flags[f] = v;
      else { invalid.push({ line: i + 1, reason: `${f} weder boolean noch null` }); return; }
    }
    let price = null;
    if (o.price !== undefined && o.price !== null) {
      if (typeof o.price !== 'number' || !Number.isFinite(o.price) || o.price <= 0) {
        invalid.push({ line: i + 1, reason: 'price ungültig' }); return;
      }
      price = o.price;
    }
    rows.push({ symbol: o.symbol, at: o.at, flags, price });
  });
  return { rows, invalid };
}

// Erster Preis mit Zeit in [target, target+5min]; priced ist nach at aufsteigend sortiert.
function firstPriceInWindow(priced, target) {
  let lo = 0, hi = priced.length;
  while (lo < hi) { const m = (lo + hi) >> 1; if (priced[m].at < target) lo = m + 1; else hi = m; }
  const p = priced[lo];
  return p && p.at <= target + WINDOW_MS ? p : null;
}

const flagKey = (v) => (v === null ? 'null' : String(v));

function newCell() {
  return { n: 0, withPrice: 0, noPrice: 0, locked: 0, horizons: {} };
}
function newHorizon() {
  return { returns: 0, noEntryPrice: 0, gap: 0, locked: 0, sum: 0, min: null, max: null };
}

export function evaluate(rows) {
  const bySymbol = new Map();
  for (const r of rows) {
    if (!bySymbol.has(r.symbol)) bySymbol.set(r.symbol, []);
    bySymbol.get(r.symbol).push(r);
  }
  const out = {};
  for (const sym of [...bySymbol.keys()].sort()) {
    const list = bySymbol.get(sym).sort((a, b) => a.at - b.at);
    const priced = list.filter((r) => r.price !== null);
    const res = { observations: list.length, priced: priced.length, flags: {} };
    for (const f of FLAGS) {
      const cells = {};
      for (const r of list) {
        const c = (cells[flagKey(r.flags[f])] ??= newCell());
        c.n++;
        if (r.at >= LOCK_FROM_MS) { c.locked++; continue; }
        if (r.price === null) c.noPrice++; else c.withPrice++;
        for (const h of HORIZONS_H) {
          const hz = (c.horizons[`${h}h`] ??= newHorizon());
          if (r.price === null) { hz.noEntryPrice++; continue; }
          const target = r.at + h * HOUR_MS;
          if (target >= LOCK_FROM_MS) { hz.locked++; continue; }
          const fut = firstPriceInWindow(priced, target);
          if (!fut) { hz.gap++; continue; }
          const ret = fut.price / r.price - 1;
          hz.returns++; hz.sum += ret;
          hz.min = hz.min === null ? ret : Math.min(hz.min, ret);
          hz.max = hz.max === null ? ret : Math.max(hz.max, ret);
        }
      }
      for (const c of Object.values(cells)) {
        for (const h of HORIZONS_H) c.horizons[`${h}h`] ??= newHorizon();
        for (const hz of Object.values(c.horizons)) {
          hz.mean = hz.returns ? hz.sum / hz.returns : null;
          delete hz.sum;
        }
      }
      res.flags[f] = cells;
    }
    out[sym] = res;
  }
  return out;
}

export function run(text) {
  const { rows, invalid } = parseJsonl(text);
  return { rows: rows.length, invalid, symbols: evaluate(rows) };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const file = process.argv[2];
  if (!file) { console.error('Aufruf: node scripts/osiris_eval/eval.mjs <datei.jsonl>'); process.exit(2); }
  console.log(JSON.stringify(run(readFileSync(file, 'utf8')), null, 2));
}
