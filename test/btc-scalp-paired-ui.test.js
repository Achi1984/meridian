import assert from 'node:assert/strict';
import test from 'node:test';
import {scalpPairSummary,scalpRows} from '../v11/okx-overview.js';

test('scalper compares modeled exits for identical entries before funding',()=>{
  const report={paired_count:23,paired_net_usdt:{10:-7.2493,20:-6.1096},
    difference_20_minus_10_usdt:1.1397,coverage:{status:'complete'}};
  assert.equal(scalpPairSummary(report),'23 gemeinsame Positionen · 10 min -7,25 USDT · 20 min -6,11 USDT · Differenz (20 − 10 min) +1,14 USDT · modelliert vor Funding');
  report.coverage.status='ambiguous_truncated_journal';
  assert.match(scalpPairSummary(report),/Journalabdeckung unvollständig/);
});
test('absent comparisons, zero pairs and missing amounts have distinct labels',()=>{
  assert.equal(scalpPairSummary(undefined),null);
  assert.equal(scalpPairSummary({paired_count:0,coverage:{status:'complete'}}),'Noch keine gemeinsam geschlossenen Einstiege');
  assert.match(scalpPairSummary({paired_count:0,coverage:{status:'ambiguous_truncated_journal'}}),/Abdeckung unklar/);
  assert.match(scalpPairSummary({paired_count:1,paired_net_usdt:{10:null,20:0}}),/Daten unvollständig/);
});

test('scalper card renders the published pair inside timeout details and retains legacy aggregate rows',t=>{
  class Element {
    dataset={};
    children=[];
    style={};
    append(...items){this.children.push(...items);}
  }
  const old=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  const report={balance:997,closed:7,minutes:120,
    timeoutComparison:{arms:{10:{balance:999,closed:2},20:{balance:998,closed:3}}}};
  const details=()=>scalpRows(report).find(node=>node.dataset.comparison==='scalp');
  const before=details().children.map(node=>node.textContent);
  assert.equal(before.length,2);
  assert.match(before[1],/10 min: -1,00 USDT.*20 min: -2,00 USDT/);
  report.timeoutComparison.paired={
    paired_count:1,paired_net_usdt:{10:-0.8,20:0.2},
    difference_20_minus_10_usdt:1,coverage:{status:'complete'}
  };
  const after=details().children.map(node=>node.textContent);
  assert.deepEqual(after.slice(0,2),before);
  assert.match(after[2],/1 gemeinsame Position · 10 min -0,80 USDT · 20 min \+0,20 USDT .*\+1,00 USDT · modelliert vor Funding/);

  const paired=report.timeoutComparison.paired;
  const arm=(gross,net)=>({matched_model_count:1,unsupported_count:0,mismatch_count:0,
    usdt:{gross_move:gross,impact_cost:0.1,fees:0.2,net}});
  paired.cost_attribution={10:arm(-0.5,-0.8),20:arm(0.5,0.2)};
  const costLines=()=>details().children.slice(3).map(node=>node.textContent);
  assert.deepEqual(costLines(),[
    '10 min · Brutto -0,50 · Preiseffekt −0,10 · Gebühren −0,20 · Netto -0,80 USDT',
    '20 min · Brutto +0,50 · Preiseffekt −0,10 · Gebühren −0,20 · Netto +0,20 USDT'
  ]);
  paired.cost_attribution[20].usdt.fees=null;
  assert.deepEqual(costLines(),[]);
  paired.cost_attribution[20]=arm(0.5,0.3);
  assert.deepEqual(costLines(),[]);
  paired.cost_attribution[20]=arm(0.5,0.2);
  paired.cost_attribution[10].mismatch_count=1;
  assert.deepEqual(costLines(),[]);
});

test('scalper quote coverage renders legacy, unpaired and measured timeout results',t=>{
  class Element {
    constructor(tagName){this.tagName=tagName;this.dataset={};this.children=[];this.style={};}
    append(...items){this.children.push(...items);}
  }
  const old=globalThis.document;
  globalThis.document={createElement:tag=>new Element(tag)};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});

  const card=(report,previous)=>scalpRows(report,previous).find(node=>node.dataset.comparison==='scalp');
  const text=node=>[node.textContent,...node.children.flatMap(child=>[text(child)])].filter(Boolean).join(' ');
  const base={balance:1000,closed:0,minutes:1};
  const legacy=card({...base,quoteAudit:{timely:1,samples:2,matchedEntries:0}});
  assert.equal(legacy.children.length,2);
  assert.equal(legacy.children.some(node=>node.dataset.comparison==='scalp-quotes'),false);

  const comparison={
    status:'hypothetical_only',coverageMode:'opportunistic_observation_cadence',
    prospectiveStart:1764592560000,observedExecutions:0,eligibleClosedTrades:2,
    missingEntry:1,missingExit:2,paired:0,modeledNetUSDT:null,quoteBasedNetUSDT:null
  };
  const withComparison=(roundTripComparison,previous)=>card({...base,quoteAudit:{
    timely:0,samples:0,matchedEntries:0,roundTripComparison
  }},previous);
  const noPairs=withComparison(comparison,{querySelector:selector=>
    selector==='[data-comparison="scalp-quotes"][open]'?{}:null});
  const noPairBlock=noPairs.children.find(node=>node.dataset.comparison==='scalp-quotes');
  assert.equal(noPairBlock.open,true);
  const invalid=withComparison({...comparison,observedExecutions:1});
  assert.match(text(invalid),/Ausführungen unbekannt.*Daten unvollständig/);
  assert.doesNotMatch(text(invalid),/1 beobachtete Ausführungen/);
  const targeted=withComparison({...comparison,coverageMode:'opportunistic_entries_with_targeted_timeout_exits'});
  assert.match(text(targeted),/Einstiege stichprobenartig · Timeout-Quotes gezielt ergänzt · 0 beobachtete Ausführungen/);
  const noPairText=text(noPairBlock);
  assert.match(noPairText,/stichprobenartige Abdeckung · 0 beobachtete Ausführungen/);
  assert.match(noPairText,/Quote-Paare · 0 von 2 auswertbaren Timeout-Trades/);
  assert.match(noPairText,/Einstieg 1 · Ausstieg 2 \(kann sich überschneiden\)/);
  assert.match(noPairText,/Kein vergleichbares Ergebnis/);
  assert.doesNotMatch(noPairText,/Netto vor Funding/);
  assert.match(noPairText,/Prospektiv zugelassen ab 2025-12-01T12:36:00\.000Z/);

  const onePair=withComparison({...comparison,paired:1,missingExit:1,
    modeledNetUSDT:-0.5,quoteBasedNetUSDT:-0.75});
  const onePairText=text(onePair.children.find(node=>node.dataset.comparison==='scalp-quotes'));
  assert.match(onePairText,/Quote-Paare · 1 von 2 auswertbaren Timeout-Trades/);
  assert.match(onePairText,/Netto vor Funding · Modell -0,50 USDT · hypothetischer Orderbuchwert -0,75 USDT \(gleiche Modellmenge aus 100 USDT · verfügbare Orderbuchmenge unbekannt\)/);
});
