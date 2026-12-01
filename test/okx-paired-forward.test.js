import assert from 'node:assert/strict';
import test from 'node:test';
import {fibConfirmationRows,macdTrendRows} from '../v11/okx-overview.js';

test('prospective studies wait for matched evidence and keep funding scope visible',t=>{
  class Element{
    style={};children=[];
    append(...items){this.children.push(...items);}
  }
  const old=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  const window={start:Date.UTC(2026,11,1),end:Date.UTC(2026,11,29)};
  const summary={candidates:3,confirmed:1,paired:0,skipped:1,unresolved:1,immediateNetUSD:null,confirmedNetUSD:null};
  const fib={...window,missedBars:2,study:'fib-confirmation-15m-v1',currency:'USD',summary};
  const [scope,coverage]=fibConfirmationRows(fib);
  assert.match(scope.textContent,/01.12., 01:00 bis 29.12., 01:00 Wien.*3 von mindestens 50.*1 von mindestens 20/);
  assert.match(coverage.textContent,/0 abgeschlossene Vergleiche.*2 verpasste Kerzen/);
  assert.equal(fibConfirmationRows(fib).length,2);
  Object.assign(summary,{paired:1,immediateNetUSD:0.25,confirmedNetUSD:0});
  assert.match(fibConfirmationRows(fib)[3].children[2].textContent,/-0,25 USD · vor Funding/);
  summary.immediateNetUSD=null;
  assert.throws(()=>fibConfirmationRows(fib),/paired results/);

  const macd={...window,study:'btc-macd-4h-trend-v1',observedBars:6,missedBars:2,
    completedIntervals:0,acceptedIntervals:0,unresolvedIntervals:1,controlNetBeforeFunding:0,filteredNetBeforeFunding:0};
  assert.equal(macdTrendRows(macd).length,2);
  assert.match(macdTrendRows(macd)[0].textContent,/6 beobachtete Kerzen · 2 verpasst/);
  Object.assign(macd,{completedIntervals:2,acceptedIntervals:1,controlNetBeforeFunding:-0.32,filteredNetBeforeFunding:0.08});
  const [,intervals,control,filtered]=macdTrendRows(macd);
  assert.match(intervals.textContent,/2 von mindestens 30.*1 mit Trendfreigabe · 1 ungeklärt/);
  assert.equal(control.children[1].className,'paper-loss');
  assert.match(filtered.children[2].textContent,/\+0,40 USDT · vor Funding/);
  assert.throws(()=>macdTrendRows({...macd,acceptedIntervals:3}),/MACD sample/);
});
