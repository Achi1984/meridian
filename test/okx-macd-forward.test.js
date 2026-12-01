import assert from 'node:assert/strict';
import test from 'node:test';
import {macdRows,macdStatus} from '../v11/okx-overview.js';

const now=1800000000000;
const collecting={mode:'forward',ordersPlaced:false,replayResultsIncluded:false,status:'collecting',lastObservationAt:now};
test('status uses the observation clock and preserves terminal reasons',()=>{
  assert.equal(macdStatus(collecting,now,30)[0],'🟢');
  assert.equal(macdStatus(collecting,now+31*60000,30)[0],'🟡');
  for(const [status,label] of [['complete','Sieben-Tage-Test beendet'],['missed_observation_window','Gestoppt · Beobachtungsfenster verpasst'],
    ['blocked_missing_bar','Gestoppt · Kerze fehlt']]){
    assert.equal(macdStatus({...collecting,status},now+8*86400000,30)[1],label);
  }
  assert.throws(()=>macdStatus({...collecting,replayResultsIncluded:true},now,30));
});

test('card separates modeled outcomes, observation count and absent observed PnL',t=>{
  class Element{
    style={};children=[];dataset={};
    append(...items){this.children.push(...items);}
  }
  const old=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  const strategy={barCount:2,netPnl:-0.24,longTrades:0,shortTrades:1,closedTradeCount:0,openSide:-1};
  const baseline={barCount:2,netPnl:0.11};
  const report={...collecting,rules:{forwardBars:672,funding:'excluded'},
    comparison:{modeled:{basis:'bar_open_proxy_not_observed_execution',crossover:strategy,baseline},
      observed:{basis:'quote_observations',crossover:{fillCount:0,netPnl:null}}}};
  const [macd,hold,progress]=macdRows(report);
  assert.match(macd.children[2].textContent,/Short offen/);
  assert.equal(macd.children[1].className,'paper-loss');
  assert.equal(hold.children[1].className,'paper-gain');
  assert.match(progress.textContent,/2 \/ 672.*0 beobachtete.*Beobachteter PnL offen/);
  assert.match(hold.children[2].textContent,/MACD minus Buy-and-Hold -0,35 USDT/);
  assert.doesNotMatch(macd.children[2].textContent,/Realisiert|Ausstiegsgebühr/);
  Object.assign(strategy,{netPnl:0.36,realizedNetPnl:0.60,unrealizedNetPnl:-0.24,estimatedOpenExitFees:0.08});
  const [marked,comparison]=macdRows(report);
  assert.match(marked.children[2].textContent,/Realisiert \+0,60 USDT · Offen -0,24 USDT \(inkl\. geschätzter Ausstiegsgebühr\)/);
  assert.match(comparison.children[2].textContent,/MACD minus Buy-and-Hold \+0,25 USDT/);
  const flat={...strategy,openSide:0,netPnl:0.11,realizedNetPnl:0.11,unrealizedNetPnl:0};
  const [flatRow,tied]=macdRows({...report,comparison:{...report.comparison,modeled:{...report.comparison.modeled,crossover:flat}}});
  assert.match(flatRow.children[2].textContent,/Realisiert \+0,11 USDT/);
  assert.doesNotMatch(flatRow.children[2].textContent,/Ausstiegsgebühr/);
  assert.match(tied.children[2].textContent,/MACD minus Buy-and-Hold 0,00 USDT/);
  strategy.openPosition={side:-1,entryAt:1796127300000,entryFill:61245.9617};
  assert.match(macdRows(report)[0].children[2].textContent,/Einstieg 61.245,96 USDT.*13:15 Wien/);
  strategy.barCount=baseline.barCount=0;
  strategy.pendingSignal={side:-1,observedAt:1796126417617,eligibleBarAt:1796127300000};
  assert.match(macdRows(report)[0].textContent,/Short-Signal erfasst.*13:00.*frühester Modelleinstieg.*13:15 Wien/);
  report.status='missed_observation_window';
  assert.doesNotMatch(macdRows(report)[0].textContent,/frühester Modelleinstieg/);
  assert.equal(macdRows(report).length,1);
  assert.equal(macdRows({status:'blocked_warmup_receipt_boundary'}).length,1);
});
