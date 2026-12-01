import test from 'node:test';
import assert from 'node:assert/strict';
import {mountCarryBookObserver} from '../v11/okx-overview.js';

class Element{
  children=[];open=false;textContent='';
  get childElementCount(){return this.children.length;}
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.children=nodes;}
  addEventListener(){}
}

test('optional observer handles publication, activation, coverage and errors independently',async t=>{
  const original=globalThis.document,section=new Element(),main=new Element();
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(original===undefined)delete globalThis.document;else globalThis.document=original;});
  main.textContent='Modell-PnL -1,71 USDT';
  section.append(main);
  const refresh=mountCarryBookObserver(section);
  const [heading,body]=section.children[1].children;
  assert.match(heading.textContent,/Kursbeobachtung/);
  let now=Date.UTC(2026,11,1),status=404,payload;
  t.mock.method(Date,'now',()=>now);
  const request=t.mock.method(globalThis,'fetch',async(url,options)=>{
    assert.match(url,/btc-carry-book-observer-report\.json\?ref=paper-dashboard-data$/);
    assert.equal(options.credentials,'omit');
    return {ok:status===200,status,json:async()=>payload};
  });
  const read=async()=>{now+=61000;await refresh();return body.children.map(x=>x.textContent).join(' ');};
  await read();assert.equal(request.mock.callCount(),0);
  section.open=section.children[1].open=true;
  assert.match(await read(),/Noch kein Beobachterbericht/);
  status=500;assert.match(await read(),/nicht lesbar/);
  status=200;
  payload={config:{version:1,spot:'BTC-USDT',swap:'BTC-USDT-SWAP'},createdAt:now,start:now+3600000,armedAt:null,counts:{expectedDecisions:0},slots:[]};
  assert.match(await read(),/Aktivierung ausstehend/);
  payload.start=payload.createdAt-300000;
  payload.armedAt=now;assert.match(await read(),/Erste Beobachtung ausstehend/);
  payload.counts={expectedDecisions:2,missedSlots:1,validPairs:1,eligibleActions:0,matchedActions:0,partialCoverage:0,unresolvedDecisions:2,unresolvedReferences:2};
  payload.slots=[{slot:payload.start},{slot:payload.start+8*3600000}];
  const text=await read();
  assert.match(text,/Gültige Kurspaare 1 \/ 2/);
  assert.match(text,/ohne bestätigte Referenz 2/);
  assert.match(text,/letzter Termin/);
  assert.match(text,/Erfassungsfenster verpasst 1/);
  payload.counts.eligibleActions=1;payload.counts.partialCoverage=1;
  payload.counts.unresolvedReferences=1;
  assert.match(await read(),/vollständig abgedeckt 0 · teilweise 1/);
  payload.counts.matchedActions=2;assert.match(await read(),/nicht lesbar/);
  assert.equal(section.children[0],main);assert.equal(main.textContent,'Modell-PnL -1,71 USDT');
});
