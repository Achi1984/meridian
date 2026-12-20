import test from 'node:test';
import assert from 'node:assert/strict';
import {mountScalpers,scalperSnapshot,scalperHealth,scalperGapLabel} from '../v11/scalper-cards.js';

function sample(){
  return {mode:'paper',asof:1800000000,gaps:2,bots:['S3','S1','S2'].map(id=>({
    id,state:'Bereit',equity:1000,realized:0,open_pnl:0,fees:0,spread:0,slippage:0,funding:0,
    drawdown:0,valid:0,wins:0,trades:0,position:null
  }))};
}
test('three independent paper balances, net of execution costs exactly once',()=>{
  const data=sample();
  Object.assign(data.bots[0],{state:'Offen',realized:3,equity:1001,open_pnl:-2,fees:.63,
    position:{symbol:'BTC',side:'long',entry:60342,qty:.01,mark:60200,stop:60000,target:60600,ts:data.asof-120}});
  Object.assign(data.bots[1],{realized:-2,equity:998});
  const v=scalperSnapshot(data);
  assert.deepEqual(v.bots.map(b=>b.id),['S1','S2','S3']);
  assert.equal(v.open,1);
  assert.equal(v.bots[2].balance,1003);
  assert.equal(v.bots[2].net,1);
  assert.equal(v.net,-1);
});

test('rejects replays, partial accounts, duplicates, invalid or inconsistent numbers',()=>{
  for(const change of [d=>d.mode='replay',d=>d.bots.pop(),d=>d.bots[0].id='S2',
    d=>d.bots[0].position={},d=>d.bots[0].equity=null,d=>d.bots[0].equity=0,
    d=>d.bots[0].valid=1,d=>d.bots[0].fees=NaN,d=>d.bots[0].open_pnl=1]){
    const d=sample();change(d);assert.throws(()=>scalperSnapshot(d));
  }
});

test('failed reads, stale snapshots, future timestamps and explicit halts are never current',()=>{
  const d=sample(),v=scalperSnapshot(d),t=d.asof*1000;
  assert.equal(scalperHealth(v,false,t),'Aktuell');
  assert.match(scalperHealth(null,true,t),/nicht verfügbar/);
  assert.match(scalperHealth(v,true,t),/letzter Stand/);
  for(const at of [t-6000,t+21000])assert.match(scalperHealth(v,false,at),/veraltet/);
  assert.match(scalperHealth(scalperSnapshot({...d,error:'Bad data'}),false,t),/Datenstopp/);
});

test('warmup reports missing samples only for a valid incomplete window',()=>{
  const d=sample();
  d.window=18;
  assert.equal(scalperSnapshot(d).warmup,null);
  d.bots[0].state='Vorlauf';
  assert.equal(scalperSnapshot(d).warmup,283);
  for(const window of [301,302,-1,null,1.2])assert.equal(scalperSnapshot({...d,window}).warmup,null);
});

test('the shared cumulative gap count is independent of current worker health',()=>{
  const d=sample(),v=scalperSnapshot({...d,gaps:10});
  assert.equal(scalperHealth(v,false,v.asof*1000),'Aktuell');
  assert.equal(scalperGapLabel(v.gaps),'10 Datenlücken insgesamt · alle 3 Scalper');
  assert.match(scalperGapLabel(1),/^1 Datenlücke /);
});

function extended(){
  const asof=Math.floor(Date.now()/1000);
  return {...sample(),asof,gapStats:{last:asof-20,events24h:1,missed24h:5,missed:13,max:8},
    sentinel:{version:1,mode:'paper',start:asof-500,asof,state:'Offen',window:301,gaps:0,
      signals:2,approved:1,rejected:1,vetoes:1,trades:0,wins:0,net:1.75,equity:1001.75,
      open:{symbol:'BTC',side:'long',entry:80000,ts:asof-1},
      recent:[{ts:asof-1,symbol:'BTC',side:'long',score:93,decision:'Freigabe',reason:'Risiko geprüft'},
        {ts:asof-25,symbol:'SOL',side:'short',score:89,decision:'Veto',reason:'Buchtiefe'}],
      shadow:{net:-7.1,trades:1,wins:0,open:0,skipped:0}}};
}

test('Sentinel and virtual trades stay outside the three account totals',()=>{
  const v=scalperSnapshot(extended());
  assert.equal(v.open,0);assert.equal(v.net,0);assert.equal(v.sentinel.net,1.75);
  assert.equal(v.sentinel.shadow.net,-7.1);assert.equal(v.gapStats.events24h,1);
  assert.equal(scalperSnapshot(sample()).invalidSentinel,false);
});

test('bad optional diagnostics are isolated from the main balances',()=>{
  for(const change of [s=>s.mode='live',s=>s.start=null,s=>s.asof--,s=>s.net=0,s=>s.shadow=null,
    s=>s.recent[0].reason='<script>',s=>s.recent[1].symbol='BAD',s=>s.recent[0].score=101,
    s=>s.open.entry=0,s=>s.approved++,s=>s.recent[0]=null]){
    const d=extended();change(d.sentinel);d.gapStats.max=100;
    const v=scalperSnapshot(d);
    assert.equal(v.sentinel,null);assert.equal(v.invalidSentinel,true);
    assert.equal(v.gapStats,null);assert.equal(v.bots.length,3);
  }
});

test('the panel clears risk decisions after data stops, failed reads or legacy responses',async t=>{
  let refresh,source=extended();
  class Element {
    children=[];style={};classList={toggle(){}};isConnected=true;
    append(...nodes){this.children.push(...nodes)}
    replaceChildren(...nodes){this.children=nodes}
    set textContent(value){this.replaceChildren(value)}
    get textContent(){return this.hidden?'':this.children.map(n=>n.textContent??n).join('')}
    get childElementCount(){return this.children.filter(n=>n instanceof Element).length}
    attachShadow(){return this.shadowRoot=new Element()}
    setAttribute(){} remove(){}
    addEventListener(name,fn){if(name==='click')refresh=fn}
  }
  const doc=globalThis.document,container=new Element();
  globalThis.document={createElement:()=>new Element(),createElementNS:()=>new Element(),
    addEventListener(){},removeEventListener(){}};
  t.after(()=>{if(doc===undefined)delete globalThis.document;else globalThis.document=doc});
  const destroy=mountScalpers(container,async()=>source);
  try{
    await new Promise(resolve=>setImmediate(resolve));
    const section=container.children[0].shadowRoot.children[1];
    for(const text of ['Meridian Sentinel','1.001,75','Freigabe · Risiko geprüft','Veto · Buchtiefe',
      '−7,10 USDT','BTC LONG','24 h · 1 Lücke · 5 s'])assert.ok(section.textContent.includes(text),text);
    source=null;await refresh();
    assert.doesNotMatch(section.textContent,/Freigabe|freigegeben/);
    source={...extended(),error:'Data unavailable'};await refresh();
    assert.match(section.textContent,/Keine aktuelle Entscheidung/);
    assert.doesNotMatch(section.textContent,/Freigabe|freigegeben/);
    source={...sample(),asof:source.asof};await refresh();
    assert.doesNotMatch(section.textContent,/Sentinel|24 h/);
    assert.match(section.textContent,/Orderflow/);
  }finally{destroy()}
});
