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
  ],2),'Geschlossene Trades · vorläufig realisierter PnL +0,75 USDT · 2 betroffene Trades · 3 UTC-Stunden');
});

test('BTC Compounder funding label shows verified empty coverage as zero',()=>{
  assert.equal(compoundFundingLabel([trade([]),trade([])],2),
    'Geschlossene Trades · Funding-Abdeckung vollständig · 0 betroffene Trades · 0 UTC-Stunden');
});

test('BTC Compounder funding labels keep Long and Short coverage separate',()=>{
  assert.equal(compoundFundingLabel([trade([hour,hour+3600000])],1),
    'Geschlossene Trades · vorläufig realisierter PnL 0,00 USDT · 1 betroffener Trade · 2 UTC-Stunden');
  assert.equal(compoundFundingLabel([trade(Array.from({length:5},(_,index)=>hour+index*3600000))],1),
    'Geschlossene Trades · vorläufig realisierter PnL 0,00 USDT · 1 betroffener Trade · 5 UTC-Stunden');
});

test('BTC Compounder funding label keeps missing and truncated journals unknown',()=>{
  for(const trades of [undefined,null,[],[trade(undefined)],[trade([hour]),trade(undefined)]]){
    assert.equal(compoundFundingLabel(trades,1),'Geschlossene Trades · Funding-Abdeckung unbekannt');
  }
});

test('BTC Compounder funding label reports known gaps but unknown provisional PnL if journal net is missing',()=>{
  assert.equal(compoundFundingLabel([{unverifiedFundingHours:[hour],funding:{compound:0,fixed:0}}],1),
    'Geschlossene Trades · realisierter PnL unbekannt · 1 betroffener Trade · 1 UTC-Stunde');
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
    assert.deepEqual(labels,['Geschlossene Trades · Funding-Abdeckung unbekannt',
      'Geschlossene Trades · vorläufig realisierter PnL -2,00 USDT · 1 betroffener Trade · 1 UTC-Stunde']);
  }
});

test('Compounder account PnL and closed journal coverage keep open and legacy scope separate',t=>{
  class Element {
    dataset={};
    children=[];
    append(...items){this.children.push(...items);}
    querySelector(){return null;}
  }
  const original=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(original===undefined)delete globalThis.document;else globalThis.document=original;});
  const account=(closed,equity)=>({equity,balance:1000,closed,drawdown:0});
  const bot=(closed,equity,position,trades)=>({
    compound:account(closed,equity),fixed:account(closed,equity),position,trades
  });
  const cards=compoundRows({bots:{
    Long:bot(0,1004,{unverifiedFundingHours:[hour]},[]),
    Short:bot(1,997,{at:hour},[{fees:{},funding:{},net:{}}])
  }},new Element());
  const cardText=node=>[node.textContent??'',...(node.children??[]).map(cardText)].join(' ');
  assert.match(cardText(cards[0]),/Konto-PnL · offene Position: Funding ungeklärt/);
  assert.match(cardText(cards[0]),/Geschlossene Trades · Funding-Abdeckung vollständig · 0 betroffene Trades/);
  assert.match(cardText(cards[0]),/0 Trades geschlossen/);
  assert.match(cardText(cards[1]),/Konto-PnL · offene Position: Funding-Abdeckung unbekannt/);
  assert.match(cardText(cards[1]),/Geschlossene Trades · Funding-Abdeckung unbekannt/);
  assert.match(cardText(cards[1]),/1 Trades geschlossen/);
});

test('only the focus short card attributes results to funding-verified pairs',t=>{
  class Element {
    dataset={};
    children=[];
    append(...items){this.children.push(...items);}
    querySelector(){return null;}
  }
  const original=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(original===undefined)delete globalThis.document;else globalThis.document=original;});
  const account={equity:1015,balance:1015,closed:4,drawdown:0};
  const bot={compound:account,fixed:account,trades:[]};
  const verifiedPairs={count:3,differenceUSDT:-0.36,largestWinnerCompoundNetUSDT:29.33,
    compoundNetWithoutLargestWinnerUSDT:-9.88};
  const cards=compoundRows({bots:{Long:bot,Short:bot},shortSizingComparison:{verifiedPairs}},new Element());
  const labels=cards.map(card=>card.children.map(row=>row.textContent).join(' '));
  assert.doesNotMatch(labels[0],/Gleiche Einstiege/);
  assert.match(labels[1],/3 von 4 Abschlüssen.*-0,36 USDT/);
  assert.match(labels[1],/bester Compound-Trade \+29,33 USDT · übrige zusammen -9,88 USDT/);
});
