// M1.6 – Unabhängige Referenztests für Zeitstempel und Datengrenze.
// Eigenständig: lokale Referenzfunktion und lokale Fixtures, keine Live-Zugriffe,
// keine Importe aus dem Produktivcode. Jahr 2027 ist gesperrt.
import test from 'node:test';
import assert from 'node:assert/strict';

const NOW_MS = Date.parse('2026-12-23T12:00:00Z'); // fester Referenzzeitpunkt
const LOCK_MS = Date.parse('2027-01-01T00:00:00Z'); // ab hier gesperrt

// Referenz: Sekunden (<1e11), Millisekunden (<1e14) oder ISO-8601 mit Zeitzone -> ms; sonst null.
function toMs(v) {
  if (typeof v === 'number' || (typeof v === 'string' && /^\d+(\.\d+)?$/.test(v.trim()))) {
    const n = Number(v);
    if (!Number.isFinite(n) || n <= 0) return null;
    if (n < 1e11) return Math.round(n * 1000);
    if (n < 1e14) return Math.round(n);
    return null;
  }
  if (typeof v === 'string') {
    const s = v.trim();
    if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$/.test(s)) return null;
    const t = Date.parse(s);
    return Number.isFinite(t) ? t : null;
  }
  return null;
}

function check(v, now = NOW_MS) {
  const ms = toMs(v);
  if (ms === null) return { ok: false, reason: 'ungueltig' };
  if (ms >= LOCK_MS) return { ok: false, reason: 'gesperrt-2027', ms };
  if (ms > now) return { ok: false, reason: 'zukunft', ms };
  return { ok: true, ms };
}

const REF = Date.parse('2026-12-01T00:00:00Z');

test('Sekunden, Millisekunden und ISO ergeben denselben Zeitpunkt', () => {
  for (const v of [REF / 1000, REF, '2026-12-01T00:00:00Z', '2026-12-01T01:00:00+01:00', String(REF / 1000), String(REF)]) {
    assert.deepEqual(check(v), { ok: true, ms: REF }, String(v));
  }
});

test('Sekundenbruchteile bleiben erhalten', () => {
  assert.equal(check(REF / 1000 + 0.5).ms, REF + 500);
  assert.equal(check('2026-12-01T00:00:00.250Z').ms, REF + 250);
});

test('Grenze: genau jetzt erlaubt, eine Millisekunde später Zukunft', () => {
  assert.equal(check(NOW_MS).ok, true);
  assert.deepEqual(check(NOW_MS + 1), { ok: false, reason: 'zukunft', ms: NOW_MS + 1 });
  assert.equal(check(NOW_MS / 1000 + 1).reason, 'zukunft');
  assert.equal(check('2026-12-23T12:00:01Z').reason, 'zukunft');
});

test('2027 ist gesperrt, auch wenn „jetzt“ später läge', () => {
  const late = Date.parse('2030-01-01T00:00:00Z');
  const fixtures = [
    LOCK_MS, LOCK_MS / 1000, '2027-01-01T00:00:00Z', '2027-06-16T00:00:00Z',
    '2027-12-31T23:59:59.999Z', '2027-01-01T00:30:00+01:00'.replace('+01:00', '+00:00'),
  ];
  for (const v of fixtures) {
    assert.equal(check(v, late).reason, 'gesperrt-2027', String(v));
    assert.equal(check(v).ok, false, String(v));
  }
});

test('Letzte Millisekunde 2026 liegt vor der Sperre; Offset zählt in UTC', () => {
  assert.equal(check('2026-12-31T23:59:59.999Z', LOCK_MS).ok, true);
  // 2027-01-01 00:30 in +01:00 ist noch 2026 UTC, aber Zukunft relativ zu NOW_MS
  assert.equal(check('2027-01-01T00:30:00+01:00').reason, 'zukunft');
  // 2026-12-31 23:30 -05:00 ist 2027 UTC -> gesperrt
  assert.equal(check('2026-12-31T23:30:00-05:00').reason, 'gesperrt-2027');
});

test('Ungültige Werte werden abgelehnt', () => {
  for (const v of [null, undefined, '', 'abc', NaN, Infinity, -1, 0, {}, [], true,
    '2026-12-01', '2026-12-01T00:00:00', '2026-13-01T00:00:00Z', 1e14, 1e16]) {
    assert.deepEqual(check(v), { ok: false, reason: 'ungueltig' }, String(v));
  }
});

test('Sekunden-/Millisekunden-Verwechslung wird nicht still akzeptiert', () => {
  // Millisekundenwert als Sekunden gelesen läge im fernen Jahr -> darf nie ok sein
  assert.equal(check(REF * 1000).ok, false);
  // Sehr kleine Sekundenwerte sind 1970, aber nicht Zukunft/gesperrt
  assert.equal(check(1).ms, 1000);
});
