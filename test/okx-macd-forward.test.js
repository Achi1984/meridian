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
  strategy.barCount=baseline.barCount=0;
  assert.equal(macdRows(report).length,1);
  assert.equal(macdRows({status:'blocked_warmup_receipt_boundary'}).length,1);
});
