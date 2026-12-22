import test from 'node:test';
import assert from 'node:assert/strict';
import {liquidationNotice, mountPionexLiquidationWarning, monitorForSnapshot} from '../v11/pionex-liquidation-warning.js';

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

test('confirmed breaches stay visible and only fresh, reconciled, allowlisted reasons appear',()=>{
  const partial={...monitor,status:'ALERT_PARTIAL',coverageComplete:false,alerts:[row],unknownCount:2,
    unknownReasons:{BOT_MARK:1,BOUNDARY:1}};
  const notice=liquidationNotice(partial,now);
  assert.match(notice.detail,/Markpreis.*Liquidationsgrenze/);
  assert.equal(notice.alerts.length,1);
  assert.match(notice.title,/Liquidationswarnung/);
  for(const unknownReasons of [{BOT_MARK:1},{BOT_MARK:2,privateText:1},{BOT_MARK:1,privateText:1},{BOT_MARK:-1,BOUNDARY:3},null])
    assert.doesNotMatch(liquidationNotice({...partial,unknownReasons},now).detail,/Markpreis|privateText|Liquidationsgrenze/);
  assert.doesNotMatch(liquidationNotice(partial,now+1800000).detail,/Markpreis|Liquidationsgrenze/);
});

test('legacy snapshot attributes verified Lite exclusions only to a matching and reconciled read',()=>{
  const at=monitor.checkedAt;
  const data={pionexLiquidationMonitor:{...monitor,status:'PARTIAL',attemptAt:at,coverageComplete:false,unknownCount:1},
    pionexAccountSync:{status:'OK',lastAttemptAt:at,lastSuccessAt:at},
    pionexAccount:{futuresPositionOmittedCount:0,futuresPositionsComplete:true,futuresPositionCount:0,
      walletBotRisk:{normalizedRows:2,apiRows:3,unsupportedRows:1,supportedScope:{exclusionsVerified:true,excludedRows:1}}}};
  const notice=liquidationNotice(monitorForSnapshot(data),now);
  assert.match(notice.detail,/1 × Futures Lite/);
  assert.match(notice.title,/unvollständig/);
  assert.equal(monitorForSnapshot(null),null);
  for(const mutate of [d=>d.pionexAccountSync.lastSuccessAt=null,d=>d.pionexAccount.walletBotRisk.supportedScope.exclusionsVerified=false,
    d=>d.pionexAccount.futuresPositionCount=1,d=>d.pionexLiquidationMonitor.unknownCount=2,d=>d.pionexAccount.walletBotRisk.apiRows=4]){
    const copy=structuredClone(data);mutate(copy);
    assert.equal(monitorForSnapshot(copy).unknownReasons,undefined);
  }
  assert.equal(data.pionexLiquidationMonitor.unknownReasons,undefined);
});

test('Lite counts and specific failure are visible for current reads only',()=>{
  const data={...monitor,status:'PARTIAL',coverageComplete:false,unknownCount:1,
    liteCoverage:{checked:0,total:1},unknownReasons:{LITE_SYMBOL:1}};
  assert.match(liquidationNotice(data,now).detail,/Futures Lite: 0 von 1 geprüft.*Kontrakt nicht bestätigt/);
  assert.doesNotMatch(liquidationNotice(data,now+1800000).detail,/Futures Lite/);
});

test('recent margin change is separate from coverage and expires',()=>{
  const data={...monitor,status:'PARTIAL',coverageComplete:false,liteChange:{at:now,kind:'margin'}};
  assert.match(liquidationNotice(data,now).detail,/Dynamische Margin geändert/);
  assert.doesNotMatch(liquidationNotice(data,now+900000).detail,/Margin geändert/);
});

test('stress appears separately and expires without changing verified alerts',()=>{
  const data={...monitor,status:'PARTIAL',coverageComplete:false,liteStress:{at:now,warnings:['X']}};
  assert.match(liquidationNotice(data,now).detail,/Modellwarnung/);
  assert.deepEqual(liquidationNotice(data,now).alerts,[]);
  assert.doesNotMatch(liquidationNotice(data,now+900000).detail,/Modellwarnung/);
});
