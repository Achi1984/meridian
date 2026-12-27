#!/usr/bin/env node
// Unabhängige Prüfung des Ressourcenparsers (#3049): Zeitgrenze und Datentrennung.
// Aufruf: node ios/qa/native-report-check.mjs <pfad-zum-parser.js>
//         node ios/qa/native-report-check.mjs --selftest   (temporäre Referenz-Fixture)
// Annahmen (Auftrag lässt sie offen): Ungültige Eingaben (falscher Modus, Zukunft,
// 2027, kaputtes asOf) werden abgelehnt: Exception ODER Ergebnis ohne Zeilen.
// Fehlendes returnPct ergibt eine Zeile mit net:null. Kein Netz, keine Live-Zugriffe.
import vm from 'node:vm';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import assert from 'node:assert/strict';

const FIXTURE = `
function decodeReport(key, text) {
  if (key !== 'mt') throw new Error('key');
  const p = JSON.parse(text);
  if (p.mode !== 'paper') throw new Error('mode');
  const at = Date.parse(p.asOf);
  if (!Number.isFinite(at) || at > Date.now() || new Date(at).getUTCFullYear() >= 2027) throw new Error('time');
  const ok = typeof p.returnPct === 'number' && Number.isFinite(p.returnPct);
  return JSON.stringify({ at, rows: [{ net: ok ? p.returnPct : null, unit: '%' }] });
}`;

let file = process.argv[2];
let tmp;
if (!file || file === '--selftest') {
  tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'native-report-'));
  file = path.join(tmp, 'fixture.js');
  fs.writeFileSync(file, FIXTURE);
}
const code = fs.readFileSync(file, 'utf8');
const ctx = vm.createContext({ JSON, Date, Math, Number, Object, Array, String, Error });
vm.runInContext(code, ctx, { filename: file, timeout: 5000 });
assert.equal(typeof ctx.decodeReport, 'function', 'decodeReport fehlt');

const run = (payload) => ctx.decodeReport('mt', JSON.stringify(payload));
const rejected = (payload) => {
  let out;
  try { out = run(payload); } catch { return true; }
  try { const r = JSON.parse(out); return !r || !Array.isArray(r.rows) || r.rows.length === 0; }
  catch { return true; }
};
const iso = (ms) => new Date(ms).toISOString();
const good = { mode: 'paper', asOf: iso(Date.now() - 3600e3), returnPct: 1.25 };

test('gültige Daten', () => {
  const r = JSON.parse(run(good));
  assert.equal(r.at, Date.parse(good.asOf));
  if (tmp) assert.deepEqual(r.rows,[{net:1.25,unit:'%'}]);
  else assert.deepEqual(r.rows, [{ id:'mt', name:'MT Multi-Asset', group:'Forward', at:r.at, note:'Vorwärtstest', net: 1.25, unit: '%' }]);
});
test('negativer Wert und Null bleiben Zahlen', () => {
  assert.equal(JSON.parse(run({ ...good, returnPct: -3.5 })).rows[0].net, -3.5);
  assert.equal(JSON.parse(run({ ...good, returnPct: 0 })).rows[0].net, 0);
});
test('fehlendes returnPct ergibt net:null, nicht 0', () => {
  const { returnPct, ...rest } = good;
  const r = JSON.parse(run(rest));
  assert.equal(r.rows[0].net, null);
  assert.equal(r.rows[0].unit, '%');
});
test('returnPct null oder Text ergibt net:null', () => {
  for (const v of [null, 'abc', '']) assert.equal(JSON.parse(run({ ...good, returnPct: v })).rows[0].net, null);
});
test('falscher oder fehlender Modus wird abgelehnt', () => {
  for (const mode of ['live', 'demo', 'Paper', '', undefined, null]) assert.ok(rejected({ ...good, mode }), String(mode));
});
test('Zukunft wird abgelehnt', () => {
  for (const d of [1, 7, 400]) assert.ok(rejected({ ...good, asOf: iso(Date.now() + d * 86400e3) }), `+${d}d`);
});
test('2027 wird abgelehnt', () => {
  for (const asOf of ['2027-01-01T00:00:00Z', '2027-06-16T12:00:00Z', '2027-12-31T23:59:59Z']) assert.ok(rejected({ ...good, asOf }), asOf);
});
test('fehlendes oder kaputtes asOf wird abgelehnt', () => {
  assert.ok(rejected({ mode: 'paper', returnPct: 1 }));
  for (const asOf of ['', 'gestern', null]) assert.ok(rejected({ ...good, asOf }), String(asOf));
});
test('Altdaten (2026, Vergangenheit) bleiben gültig', () => {
  const r = JSON.parse(run({ ...good, asOf: '2026-01-02T03:04:05Z' }));
  assert.equal(r.at, Date.parse('2026-01-02T03:04:05Z'));
});
test('Rückgabe ist JSON-Text', () => {
  assert.equal(typeof run(good), 'string');
});

if (tmp) test.after(() => fs.rmSync(tmp, { recursive: true, force: true }));
