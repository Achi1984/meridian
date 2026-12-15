import assert from 'node:assert/strict';
import test from 'node:test';
import {gridRows} from '../v11/okx-overview.js';

test('December window in the existing grid card follows the published lifecycle',t=>{
  class Element{
    style={};dataset={};children=[];
    append(...items){this.children.push(...items);}
  }
  const old=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  const account={fills:0,equity:1000};
  const legacy={accounts:{fixed:account,adaptive:account,model:account}};
  const base=gridRows(legacy);
  assert.equal(base.length,4);
  const startInclusive=Date.UTC(2026,11,2),endExclusive=Date.UTC(2026,11,9);
  const study={study:'1831-frozen-btc-spot-grid',instrument:'BTC-USDT',market:'spot',bar:'15m',
    startInclusive,endExclusive,barsCovered:0,barsExpected:672};
  const arm=(delta,fills)=>({fills,markToMarket:{equity:1001+delta,vsHold:delta},
    hypotheticalLiquidation:{equity:1000.4+delta,vsHold:delta}});
  study.arms={fixed:arm(2,1),adaptive:arm(-3,4),model:arm(0,0),hold:arm(0,0)};
  const render=()=>gridRows({...legacy,decemberWindow:study},{querySelector:s=>s==='[data-comparison="december-grid"][open]'}).at(-1);
  for(const [phase,label] of [['scheduled','Geplant'],['waiting','Wartet auf erste vollständige Kerze']]){
    study.phase=phase;
    const pending=render();
    assert.match(pending.textContent,new RegExp(label+'.*02.12., 01:00 bis 09.12., 01:00 Wien'));
    assert.equal(pending.children.length,0);
    assert.doesNotMatch(pending.textContent,/USDT|Marktwert|Endstand/);
  }
  Object.assign(study,{phase:'collecting',barsCovered:1,valuationAt:startInclusive+900000,provisional:true});
  const detail=render();
  assert.equal(detail.open,true);
  assert.match(detail.children[0].textContent,/Vorläufig · 1 \/ 672 Kerzen/);
  const text=detail.children.map(x=>x.textContent.replaceAll(/\s/g,' '));
  assert.match(text[1],/Bewertung am 02.12., 01:15 Wien/);
  assert.match(text[2],/Fest · Marktwert 1[. ]003,00 USDT \(\+2,00 USDT ggü. Halten\).*hypothetischem Verkauf 1[. ]002,40 USDT/);
  assert.match(text[3],/Adaptiv.*-3,00 USDT ggü. Halten/);
  assert.match(text[4],/KI-Filter.*0 modellierte Ausführungen/);
  assert.match(text[5],/^Halten · Marktwert .*hypothetischem Verkauf/);
  Object.assign(study,{phase:'final',barsCovered:672,valuationAt:endExclusive,provisional:false});
  assert.match(render().children[0].textContent,/Endstand · 672 \/ 672 Kerzen/);
  study.arms.fixed.markToMarket.equity=null;
  assert.equal(render().textContent,'Dezembervergleich · Daten unvollständig');
  assert.deepEqual(gridRows({...legacy,decemberWindow:study}).slice(0,4),base);
});
