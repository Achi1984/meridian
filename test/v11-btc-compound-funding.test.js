import assert from 'node:assert/strict';
import test from 'node:test';
import {compoundFundingLabel,compoundRows} from '../v11/okx-overview.js';

const hour=Date.UTC(2026,0,1);
const trade=(unverifiedFundingHours,compound=0)=>({
  unverifiedFundingHours,
  net:{compound},
  funding:{compound:0,fixed:0}
});

test('BTC Compounder funding label reports provisional PnL and distinct unresolved UTC hours',()=>{
  assert.equal(compoundFundingLabel([
    trade([hour,hour+3600000],1.25),
    trade([hour+3600000,hour+7200000],-0.5)
  ],2),'Vorläufiger PnL +0,75 USDT · 2 betroffene Trades · 3 UTC-Stunden');
});

test('BTC Compounder funding label shows verified empty coverage as zero',()=>{
  assert.equal(compoundFundingLabel([trade([]),trade([])],2),
    'Funding-Abdeckung vollständig · 0 betroffene Trades · 0 UTC-Stunden');
});

test('BTC Compounder funding labels keep Long and Short coverage separate',()=>{
  assert.equal(compoundFundingLabel([trade([hour,hour+3600000])],1),
    'Vorläufiger PnL 0,00 USDT · 1 betroffener Trade · 2 UTC-Stunden');
  assert.equal(compoundFundingLabel([trade(Array.from({length:5},(_,index)=>hour+index*3600000))],1),
    'Vorläufiger PnL 0,00 USDT · 1 betroffener Trade · 5 UTC-Stunden');
});

test('BTC Compounder funding label keeps missing and truncated journals unknown',()=>{
  for(const trades of [undefined,null,[],[trade(undefined)],[trade([hour]),trade(undefined)]]){
    assert.equal(compoundFundingLabel(trades,1),'Funding-Abdeckung unbekannt');
  }
});

test('BTC Compounder funding label reports known gaps but unknown provisional PnL if journal net is missing',()=>{
  assert.equal(compoundFundingLabel([{unverifiedFundingHours:[hour],funding:{compound:0,fixed:0}}],1),
    'Vorläufiger PnL unbekannt · 1 betroffener Trade · 1 UTC-Stunde');
});

test('both Compounder cards render when one journal is malformed', t=>{
  class Element {
    dataset={};
    children=[];
    append(...items){this.children.push(...items);}
    querySelector(){return null;}
  }
  const original=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(original===undefined)delete globalThis.document;else globalThis.document=original;});
  const account={equity:1000,balance:1000,closed:1,drawdown:0};
  const bot=trades=>({compound:account,fixed:account,trades});
  for(const journal of [{},[null],null,undefined,[]]){
    const report={bots:{Long:bot(journal),Short:bot([trade([hour],-2)])}};
    const cards=compoundRows(report,new Element());
    const labels=cards.map(card=>card.children[0].children[0].children.at(-1).textContent);
    assert.deepEqual(labels,['Funding-Abdeckung unbekannt',
      'Vorläufiger PnL -2,00 USDT · 1 betroffener Trade · 1 UTC-Stunde']);
  }
});
