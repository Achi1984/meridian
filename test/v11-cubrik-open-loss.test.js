import {test} from 'node:test';
import assert from 'node:assert/strict';
import {cubrikDemoStatus} from '../v11/paper-status.js';

const now = Date.UTC(2026, 11, 19, 10);
const row = (name, openUsd, realizedUsd = 0) => ({name, trades: 0, openUsd, realizedUsd});
function status(agents, age = 0) {
  return cubrikDemoStatus({id:'MERIDIAN-AURUM-CUBRIK-DEMO', account:'demo', asOf:now-age, agents}, now);
}

test('ledger snapshot separates open losses from realized gains and costs', () => {
  const lines = status([row('Gold',0,1853.71), row('D2',-1110.23), row('MT',-41.83,-31.98)])[4];
  assert.match(lines.join('\n'), /Offen im Ledger · netto −1[.\s]152,06 USD/);
  assert.match(lines.join('\n'), /D2 · −1[.\s]110,23 USD · 96,4 %/);
});

test('open gains never shrink gross loss denominator, even when net positive', () => {
  const lines = status([row('A',-20), row('B',-5), row('C',35)])[4].join('\n');
  assert.match(lines, /netto \+10,00 USD .*−25,00 USD/);
  assert.match(lines, /A · −20,00 USD · 80,0 %/);
});

test('ties include all leaders and cent amounts', () => {
  const lines = status([row('A',-0.01), row('B',-0.01)])[4].join('\n');
  assert.match(lines, /A \/ B · je −0,01 USD · 50,0 %/);
});

test('no losses, invalid entries and stale data remain distinct', () => {
  for (const n of [0,1]) {
    const lines = status([row('A',n)])[4].join('\n');
    assert.doesNotMatch(lines,/Größter offener Verlust|NaN|Infinity/);
  }
  assert.equal(status([row('A',null)])[0], 'unknown');
  assert.equal(status([row('A',-5)], 37*3600000)[1], 'Stand veraltet');
});
