import assert from 'node:assert/strict';
import test from 'node:test';
import {daytraderRows} from '../v11/okx-overview.js';

class Element{
  constructor(name){this.name=name;this.children=[];this.dataset={};this.style={};}
  append(...items){this.children.push(...items);}
  prepend(...items){this.children.unshift(...items);}
  querySelector(selector){
    if(selector!=='small')return null;
    return this.children.find(child=>child instanceof Element&&child.name==='small')??null;
  }
  set textContent(value){this._text=String(value);this.children=[];}
  get textContent(){return (this._text||'')+this.children.map(child=>
    child instanceof Element?child.textContent:String(child)).join('');}
}

function render(t,report){
  const old=globalThis.document;
  globalThis.document={createElement:name=>new Element(name)};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  return daytraderRows(report,{querySelector:()=>null});
}

function metric(rows,name){
  const row=rows.find(item=>item.children?.[0]?.textContent===name);
  assert.ok(row,'missing metric '+name);
  return row.textContent;
}

test('open position shows daily realized PnL, latest valuation time and drawdown separately',t=>{
  const at=Date.UTC(2026,11,3,9,15);
  const report={
    marketTrend:{closedAt:at,daytrader:{
      signal:'long',closedCount:2,realizedBeforeFundingUSDT:1.75,
      position:{side:'long',entry:100,stop:95,remaining:.5,markAt:at,openPnlBeforeFundingUSDT:.4}
    }},
    daytraderDashboard:{
      day:'2026-12-03',realizedBeforeFundingUSDT:'1.25',
      openValuation:{at,pnlBeforeFundingUSDT:'0.4'},
      observedDrawdown:{status:'available',usdt:'0.65',valuationCount:4,
        largestGapMs:1800000,unvaluedSnapshots:0}
    }
  };
  const rows=render(t,report);

  assert.match(metric(rows,'Tagesergebnis'),/PnL \+1,25 USDT.*realisiert vor Funding/);
  assert.match(metric(rows,'Letzte offene Bewertung'),/PnL \+0,40 USDT.*Stand .*Wien/);
  assert.match(metric(rows,'Beobachteter Drawdown'),/0,65 USDT.*4 Bewertungen · größte Lücke 30 min/);
  assert.match(metric(rows,'Kumuliert realisiert'),/PnL \+1,75 USDT/);
});

test('closed trade keeps daily result but does not invent an open mark or missing drawdown',t=>{
  const report={
    marketTrend:{closedAt:Date.UTC(2026,11,3,10),daytrader:{
      signal:'neutral',closedCount:1,realizedBeforeFundingUSDT:2
    }},
    daytraderDashboard:{
      day:'2026-12-03',realizedBeforeFundingUSDT:'2',
      openValuation:null,
      observedDrawdown:{status:'unavailable',usdt:null,valuationCount:1,
        largestGapMs:null,unvaluedSnapshots:2}
    }
  };
  const rows=render(t,report);

  assert.match(metric(rows,'Tagesergebnis'),/PnL \+2,00 USDT/);
  assert.match(metric(rows,'Letzte offene Bewertung'),/nicht verfügbar.*Keine offene Bewertung/);
  assert.match(metric(rows,'Beobachteter Drawdown'),/nicht verfügbar.*1 Bewertungen · größte Lücke nicht verfügbar.*Historie nicht verfügbar/);
});

test('legacy snapshot without dashboard history fails closed for new metrics',t=>{
  const rows=render(t,{
    marketTrend:{closedAt:Date.UTC(2026,11,3,10),daytrader:{
      signal:'neutral',closedCount:0,realizedBeforeFundingUSDT:0
    }}
  });
  assert.match(metric(rows,'Tagesergebnis'),/nicht verfügbar/);
  assert.match(metric(rows,'Letzte offene Bewertung'),/nicht verfügbar/);
  assert.match(metric(rows,'Beobachteter Drawdown'),/nicht verfügbar.*größte Lücke nicht verfügbar/);
});
