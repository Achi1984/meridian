// Isolierte Vertragstests für den öffentlichen V12-Bericht (v12-data: output/report.json).
// Nur lokale Mini-Fixtures: kein Netz, keine Dateizugriffe, keine Konten.
import test from 'node:test';
import assert from 'node:assert/strict';

const NUMERIC = ['net', 'ex_best', 'pf', 'drawdown'];
const AS_OF = '2026-12-20T12:00:00.000Z';
const AS_OF_MS = Date.parse(AS_OF);
const SKEW_MS = 5 * 60 * 1000;
const isTime = v => typeof v === 'string' && Number.isFinite(Date.parse(v));
const isMs = v => Number.isFinite(v);

// Regeln wie im Dashboard (v12/index.html render) plus Datenvertrag für null und Zukunft.
export function validateReport(report, now = AS_OF_MS) {
  const errors = [];
  const fail = m => errors.push(m);
  if (!report || typeof report !== 'object' || Array.isArray(report)) return ['report'];
  if (!isTime(report.as_of)) fail('as_of');
  else if (Date.parse(report.as_of) > now + SKEW_MS) fail('as_of_future');
  if (!Number.isInteger(report.trials) || report.trials < 0) fail('trials');
  const s = report.scanner;
  if (!s || typeof s !== 'object' || Array.isArray(s)) fail('scanner');
  const r = report.research;
  if (!r || !Array.isArray(r.rows)) { fail('research.rows'); return errors; }
  const limit = isTime(report.as_of) ? Math.min(now, Date.parse(report.as_of)) + SKEW_MS : now;
  for (const key of ['as_of', 'forward_start', 'challenger_start']) {
    if (r[key] != null && (!isTime(r[key]) || Date.parse(r[key]) > limit)) fail('research.' + key);
  }
  for (const key of ['start', 'end', 'split']) {
    if (r[key] != null && (!isMs(r[key]) || r[key] > limit)) fail('research.' + key);
  }
  const seen = new Set();
  r.rows.forEach((row, i) => {
    const at = 'rows[' + i + ']';
    if (!row || typeof row.variant !== 'string' || !row.variant) return fail(at + '.variant');
    if (typeof row.phase !== 'string' || !row.phase) return fail(at + '.phase');
    const id = row.phase + '/' + row.variant;
    if (seen.has(id)) fail(at + '.duplicate');
    seen.add(id);
    if (!Number.isInteger(row.trades) || row.trades < 0) fail(at + '.trades');
    for (const k of NUMERIC) {
      if (k in row && row[k] !== null && !Number.isFinite(row[k])) fail(at + '.' + k);
    }
    // Fehlend heißt null: ohne Trades darf keine erfundene Kennzahl stehen.
    if (row.trades === 0) for (const k of ['net', 'ex_best', 'pf']) {
      if (row[k] !== undefined && row[k] !== null) fail(at + '.' + k + '_without_trades');
    }
    if (row.no_losses === true && row.pf !== null && row.pf !== undefined) fail(at + '.no_losses_pf');
  });
  return errors;
}

const row = (phase, variant, extra = {}) =>
  ({ variant, phase, trades: 120, net: 12.5, ex_best: 3.2, pf: 1.4, drawdown: 0.08, status: 'Forschung', ...extra });
const missing = (phase, variant) =>
  ({ variant, phase, status: 'Voten fehlen', trades: 0, net: null, ex_best: null, pf: null, drawdown: null });
const report = (over = {}) => ({
  as_of: AS_OF, revision: 'abc', trials: 3,
  scanner: { ranked: 1000, fresh: 990, stale: 10, errors: {} },
  research: {
    as_of: AS_OF, start: AS_OF_MS - 6e9, split: AS_OF_MS - 2e9, end: AS_OF_MS - 1e8,
    forward_start: '2026-12-19T00:00:00.000Z', status: 'Test',
    rows: [row('train', 'LS01'), row('holdout', 'LS01'), row('stress', 'LS01', { net: -1 }), missing('forward', 'LS02')],
  },
  ...over,
});
const withRows = rows => report({ research: { ...report().research, rows } });

test('gültiger Mini-Bericht wird akzeptiert', () => {
  assert.deepEqual(validateReport(report()), []);
});

test('Bericht ohne Forschungszeilen ("Noch kein Nachtlauf") ist gültig', () => {
  assert.deepEqual(validateReport(report({ research: { rows: [], status: 'Noch kein Nachtlauf' } })), []);
});

test('null bleibt fehlend und wird nicht zu 0', () => {
  const r = report({ research: { ...report().research, rows: [missing('train', 'LS01')] } });
  assert.deepEqual(validateReport(r), []);
  const parsed = JSON.parse(JSON.stringify(r)).research.rows[0];
  for (const k of NUMERIC) assert.equal(parsed[k], null);
  assert.notEqual(parsed.net, 0);
});

test('erfundene Nullwerte statt fehlender Daten werden abgelehnt', () => {
  const e = validateReport(withRows([row('train', 'LS01', { trades: 0, net: 0, ex_best: 0, pf: 0 })]));
  assert.ok(e.includes('rows[0].net_without_trades'));
  assert.ok(e.includes('rows[0].pf_without_trades'));
});

test('Zahlen als Text, NaN und Infinity sind ungültig; null ist erlaubt', () => {
  assert.ok(validateReport(withRows([row('train', 'LS01', { net: '12' })])).includes('rows[0].net'));
  assert.ok(validateReport(withRows([row('train', 'LS01', { drawdown: NaN })])).includes('rows[0].drawdown'));
  assert.ok(validateReport(withRows([row('train', 'LS01', { pf: Infinity })])).includes('rows[0].pf'));
  assert.deepEqual(validateReport(withRows([row('train', 'LS01', { pf: null, no_losses: true })])), []);
});

test('keine Verluste: Profitfaktor bleibt fehlend', () => {
  assert.ok(validateReport(withRows([row('train', 'LS01', { no_losses: true, pf: 3 })])).includes('rows[0].no_losses_pf'));
});

test('Phasen bleiben getrennt: gleiche Variante je Phase, keine Dubletten', () => {
  const ok = withRows([row('train', 'LS01'), row('holdout', 'LS01'), row('stress', 'LS01'), row('forward', 'LS01')]);
  assert.deepEqual(validateReport(ok), []);
  const dup = validateReport(withRows([row('holdout', 'LS01'), row('holdout', 'LS01')]));
  assert.ok(dup.includes('rows[1].duplicate'));
  const phases = ok.research.rows.map(x => x.phase).sort();
  assert.deepEqual(phases, ['forward', 'holdout', 'stress', 'train']);
});

test('Phase fehlt, leer oder falscher Typ', () => {
  for (const phase of [undefined, '', null, 7]) {
    assert.ok(validateReport(withRows([row(phase, 'LS01')])).includes('rows[0].phase'), String(phase));
  }
});

test('Variante fehlt oder ist kein Text', () => {
  for (const variant of [undefined, '', 5]) {
    assert.ok(validateReport(withRows([row('train', variant)])).includes('rows[0].variant'));
  }
  assert.ok(validateReport(withRows([null])).includes('rows[0].variant'));
});

test('keine Zukunftsdaten: Berichtsstand und Forschungszeiten', () => {
  const future = new Date(AS_OF_MS + 3600e3).toISOString();
  assert.ok(validateReport(report({ as_of: future })).includes('as_of_future'));
  assert.ok(validateReport(report({ research: { ...report().research, forward_start: future } }))
    .includes('research.forward_start'));
  assert.ok(validateReport(report({ research: { ...report().research, end: AS_OF_MS + 86400e3 } }))
    .includes('research.end'));
  assert.ok(validateReport(report({ research: { ...report().research, as_of: future } }))
    .includes('research.as_of'));
});

test('2027 ist gesperrt: Zeitstempel im Jahr 2027 gelten bei Stand 2026 als Zukunft', () => {
  const r = report({ research: { ...report().research, challenger_start: '2027-01-01T00:00:00.000Z' } });
  assert.ok(validateReport(r).includes('research.challenger_start'));
});

test('kleine Uhrenabweichung (unter 5 Minuten) wird toleriert', () => {
  const near = new Date(AS_OF_MS + 60e3).toISOString();
  assert.deepEqual(validateReport(report({ as_of: near, research: { ...report().research, as_of: near } })), []);
});

test('Fehlerfälle: kein Objekt, kaputter Zeitstempel, Scanner, Zeilenliste, Versuche', () => {
  for (const bad of [null, undefined, 'x', 3, []]) assert.deepEqual(validateReport(bad), ['report']);
  assert.ok(validateReport(report({ as_of: 'gestern' })).includes('as_of'));
  assert.ok(validateReport(report({ as_of: undefined })).includes('as_of'));
  assert.ok(validateReport(report({ scanner: undefined })).includes('scanner'));
  assert.ok(validateReport(report({ scanner: [] })).includes('scanner'));
  assert.ok(validateReport(report({ research: undefined })).includes('research.rows'));
  assert.ok(validateReport(report({ research: { rows: {} } })).includes('research.rows'));
  assert.ok(validateReport(report({ trials: -1 })).includes('trials'));
  assert.ok(validateReport(report({ trials: 1.5 })).includes('trials'));
});

test('abgeschnittenes JSON lässt sich nicht als Bericht lesen', () => {
  const text = JSON.stringify(report());
  assert.throws(() => JSON.parse(text.slice(0, text.length - 7)));
});

test('Validierung verändert den Bericht nicht', () => {
  const r = report();
  const before = JSON.stringify(r);
  validateReport(r);
  assert.equal(JSON.stringify(r), before);
});
