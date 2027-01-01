import test from 'node:test';
import assert from 'node:assert/strict';
import { run, parseJsonl, HOUR_MS, LOCK_FROM_MS } from './eval.mjs';

const T0 = Date.UTC(2026, 5, 1);
const j = (...o) => o.map((x) => JSON.stringify(x)).join('\n');
const M = 60000;

test('Rendite 1h mit erstem Preis im Fenster, ohne Interpolation', () => {
  const r = run(j(
    { symbol: 'A', at: T0, OS01: true, OS02: false, price: 100 },
    { symbol: 'A', at: T0 + HOUR_MS + 2 * M, OS01: null, OS02: null, price: 110 },
    { symbol: 'A', at: T0 + HOUR_MS + 3 * M, OS01: null, OS02: null, price: 200 },
  ));
  const h = r.symbols.A.flags.OS01.true.horizons['1h'];
  assert.equal(h.returns, 1);
  assert.ok(Math.abs(h.mean - 0.1) < 1e-12);
  assert.equal(r.symbols.A.flags.OS02.false.horizons['1h'].returns, 1);
});

test('Lücke: Preis nach +5 min zählt nicht', () => {
  const r = run(j(
    { symbol: 'A', at: T0, OS01: true, price: 100 },
    { symbol: 'A', at: T0 + HOUR_MS + 5 * M + 1, price: 110 },
    { symbol: 'A', at: T0 + HOUR_MS + 5 * M, price: 120 },
  ));
  const h = r.symbols.A.flags.OS01.true.horizons['1h'];
  assert.equal(h.returns, 1);
  assert.ok(Math.abs(h.mean - 0.2) < 1e-12);
  const r2 = run(j(
    { symbol: 'A', at: T0, OS01: true, price: 100 },
    { symbol: 'A', at: T0 + HOUR_MS + 5 * M + 1, price: 110 },
  ));
  assert.equal(r2.symbols.A.flags.OS01.true.horizons['1h'].gap, 1);
  assert.equal(r2.symbols.A.flags.OS01.true.horizons['1h'].returns, 0);
});

test('Fehlender Einstiegspreis getrennt von Lücke und null-Flag', () => {
  const r = run(j(
    { symbol: 'A', at: T0, OS01: true },
    { symbol: 'A', at: T0 + 10 * M, OS01: null, price: 50 },
    { symbol: 'A', at: T0 + 4 * HOUR_MS, OS01: null, price: 55 },
  ));
  const t = r.symbols.A.flags.OS01;
  assert.equal(t.true.noPrice, 1);
  assert.equal(t.true.horizons['4h'].noEntryPrice, 1);
  assert.equal(t.true.horizons['4h'].gap, 0);
  assert.equal(t.null.n, 2);
  assert.equal(t.null.horizons['4h'].gap, 2); // 4h+10min liegt nach dem Preis bei 4h, 8h ohne Preis
  assert.equal(t.null.horizons['1h'].gap, 2);
});

test('Symbole getrennt, Preise nicht symbolübergreifend', () => {
  const r = run(j(
    { symbol: 'A', at: T0, OS01: true, price: 1 },
    { symbol: 'B', at: T0 + 12 * HOUR_MS, OS01: true, price: 9 },
  ));
  assert.equal(r.symbols.A.flags.OS01.true.horizons['12h'].gap, 1);
  assert.equal(r.symbols.B.observations, 1);
});

test('2027 gesperrt: Beobachtung und Ziel', () => {
  const r = run(j(
    { symbol: 'A', at: LOCK_FROM_MS - 30 * M, OS01: true, price: 100 },
    { symbol: 'A', at: LOCK_FROM_MS - HOUR_MS, OS01: false, price: 100 },
    { symbol: 'A', at: LOCK_FROM_MS + 1, OS01: true, price: 100 },
  ));
  const c = r.symbols.A.flags.OS01;
  assert.equal(c.true.locked, 1);
  assert.equal(c.true.horizons['1h'].locked, 1);
  assert.equal(c.true.horizons['1h'].returns, 0);
  assert.equal(c.false.horizons['1h'].locked, 1);
});

test('ungültige Zeilen werden gemeldet, nicht still verworfen', () => {
  const p = parseJsonl('kaputt\n{"symbol":"A","at":1,"OS01":"ja"}\n{"symbol":"A","at":1,"price":-1}\n{"symbol":"","at":1}\n');
  assert.equal(p.rows.length, 0);
  assert.equal(p.invalid.length, 4);
});

test('fehlende Flags gelten als null', () => {
  const r = run(j({ symbol: 'A', at: T0, price: 1 }));
  assert.equal(r.symbols.A.flags.OS02.null.n, 1);
});
