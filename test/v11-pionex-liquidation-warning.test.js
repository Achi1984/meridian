import test from 'node:test';
import assert from 'node:assert/strict';
import {liquidationNotice, mountPionexLiquidationWarning} from '../v11/pionex-liquidation-warning.js';

const now = Date.parse('2026-12-04T12:00:00Z');
const monitor = {checkedAt: new Date(now).toISOString(), status: 'OK', thresholdPct: 10,
  alerts: [], coverageComplete: true, checkedCount: 2, unknownCount: 0};
const row = {kind: 'bot', id: 'B000001', symbol: 'BTC_USDT_PERP', side: 'LONG',
  markPrice: 50000, liquidationPrice: 45000.5, distancePct: 9.999};

test('a fresh partial read preserves a confirmed alert and flags omissions', () => {
  const view = liquidationNotice({...monitor, alerts: [row], status: 'ALERT_PARTIAL',
    coverageComplete: false, unknownCount: 3}, now);
  assert.match(view.alerts[0], /BTC_USDT_PERP.*< 10 % Abstand/);
  assert.match(view.detail, /unvollständig.*3/);
});

test('only an internally consistent, complete current evaluation can report no breach', () => {
  assert.match(liquidationNotice(monitor, now).title, /Kein Liquidationsabstand/);
  for (const data of [null, {...monitor, status: 'UNAVAILABLE'}, {...monitor, coverageComplete: false},
    {...monitor, status: 'ALERT'}, {...monitor, alerts: [{...row, distancePct: 10}]},
    {...monitor, checkedAt: new Date(now + 60000).toISOString()}])
    assert.match(liquidationNotice(data, now).title, /unvollständig/);
});

test('expired alerts and previously unresolved alerts are distinctly historical', () => {
  const alert = {...monitor, alerts: [row], status: 'ALERT'};
  const stale = liquidationNotice(alert, now + 30 * 60000);
  assert.equal(stale.alerts.length, 0);
  assert.equal(stale.historical.length, 1);
  assert.match(stale.detail, /veraltet/);
  const unavailable = liquidationNotice({...monitor, status: 'UNAVAILABLE', unresolvedAlerts: [
    {...row, lastObservedAt: monitor.checkedAt}]}, now);
  assert.equal(unavailable.alerts.length, 0);
  assert.match(unavailable.historical[0], /Wien/);
});

test('neutral notifications retain their triggering lower or upper limit', () => {
  for (const [direction, name] of [['LONG', 'Untergrenze'], ['SHORT', 'Obergrenze']]) {
    const view = liquidationNotice({...monitor, alerts: [{...row, side: 'NEUTRAL', direction}],
      status: 'ALERT'}, now);
    assert.ok(view.alerts[0].includes('Neutral · ' + name));
  }
});

test('private panel clears prices and bot identity on lock or missing snapshot', () => {
  function element() {
    return {
      children: [], textContent: '', setAttribute(key, value) { this[key] = value; }, remove() {},
      append(...nodes) { this.children.push(...nodes); },
      prepend(node) { this.children.unshift(node); },
      replaceChildren(...nodes) { this.children = nodes; }
    };
  }
  const doc = {createElement: element};
  const parent = element();
  const panel = mountPionexLiquidationWarning(doc, parent, () => now);
  try {
    assert.equal(parent.children[0]['data-tone'], 'warn');
    panel.update(monitor);
    assert.equal(parent.children[0]['data-tone'], 'quiet');
    panel.update({...monitor, alerts: [row], status: 'ALERT'});
    assert.equal(parent.children[0]['data-tone'], 'danger');
    assert.match(JSON.stringify(parent), /45000|45.000/);
    assert.match(JSON.stringify(parent), /000001/);
    panel.update(null);
    assert.equal(parent.children[0]['data-tone'], 'warn');
    const rendered = JSON.stringify(parent);
    assert.match(rendered, /unvollständig/);
    assert.doesNotMatch(rendered, /45000|45.000|000001|BTC_USDT_PERP|Liquidationswarnung ·/);
  } finally { panel.dispose(); }
});
