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

function makerData(){
  const d=extended(),{asof}=d;
  return {...d,maker:{version:1,mode:'paper',start:asof-600,asof,state:'Limit aktiv',window:301,
    equity:1002.5,net:2.5,fees:.42,trades:3,wins:2,orders:7,filled:3,partial:1,expired:2,cancelled:1,
    adverse:1,sampled:2,takerNet:-1.25,takerTrades:5,position:null,
    order:{symbol:'ETH',side:'short',price:2440,qty:.12,until:asof+9}}};
}

function withDepth(){
  const data=makerData(),m=data.maker;
  m.depth={version:1,start:m.start,asof:m.asof,state:'Offen',net:3.25,realized:1.75,baseRealized:2.5,
    fees:.31,trades:2,wins:1,partialExits:3,reduced:4,skipped:1,filled:3,
    qty:.025,symbol:'BTC',side:'short',baseMarked:true};
  return data;
}

test('Maker V2 requires aligned sessions and remains isolated from legacy accounts',()=>{
  const v=scalperSnapshot(withDepth());
  assert.equal(v.maker.depth.net,3.25);assert.equal(v.net,0);assert.equal(v.open,0);
  for(const change of [d=>d.version++,d=>d.asof--,d=>d.start--,d=>d.net=NaN,d=>d.qty=-1,d=>d.side='',
    d=>d.baseMarked=1,d=>d.fees=-1,d=>d.partialExits=2.5,d=>d.filled=0,d=>d.wins=4]){
    const data=withDepth();change(data.maker.depth);
    const m=scalperSnapshot(data).maker;
    assert.equal(m.net,2.5);assert.equal(m.depth,null);assert.equal(m.invalidDepth,true);
  }
});

test('Maker limits, equity and trades are separate and strictly validated',()=>{
  const data=makerData(),v=scalperSnapshot(data);
  assert.equal(v.maker.net,2.5);assert.equal(v.net,0);assert.equal(v.open,0);assert.equal(v.sentinel.net,1.75);
  for(const change of [m=>m.mode='live',m=>m.asof--,m=>m.state='Offen',m=>m.order.price=NaN,
    m=>m.order.side='other',m=>m.order.qty=-1,m=>m.order.until=m.asof-1,m=>m.partial=4,
    m=>m.fees=-.02,m=>m.orders++,m=>m.sampled=4,m=>m.adverse=3,m=>m.takerNet=Infinity,
    m=>m.wins=4,m=>m.net=0,m=>m.order=undefined,m=>m.state='<img>',m=>m.window=302]){
    const d=makerData();change(d.maker);
    const bad=scalperSnapshot(d);
    assert.equal(bad.invalidMaker,true);assert.equal(bad.maker,null);
    assert.equal(bad.bots.length,3);assert.ok(bad.sentinel);
  }
  assert.equal(scalperSnapshot(sample()).invalidMaker,false);
});

test('the panel clears risk decisions and Maker quotes on stops, failed reads or legacy responses',async t=>{
  let refresh,source=makerData();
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
    for(const text of ['Maker Scalper','Limit aktiv','ETH SHORT','Limit 2.440,00','Differenz +3,75',
      '3 von 7 Limits ausgeführt','1 von 2','1.002,50','Gesamt-PnL 0,00'])assert.ok(section.textContent.includes(text),text);
    assert.doesNotMatch(section.textContent,/Maker V2/);
    source=withDepth();await refresh();
    for(const text of ['Maker V2 · Offen','V2 − V1 +0,75 USDT','0,025 BTC SHORT','+2,50 / +1,75 USDT','Teilausstiege'])
      assert.ok(section.textContent.includes(text),text);
    for(const change of [{baseMarked:false},{net:null},{state:'Datenstopp'},{asof:1}]){
      source=withDepth();Object.assign(source.maker.depth,change);await refresh();
      assert.doesNotMatch(section.textContent,/V2 − V1/);
    }
    source=withDepth();await refresh();
    source=null;await refresh();
    assert.doesNotMatch(section.textContent,/V2 − V1|BTC SHORT/);
    assert.match(section.textContent,/Kein aktueller Orderstand/);
    assert.doesNotMatch(section.textContent,/Limit aktiv|ETH SHORT/);
    source=makerData();
    Object.assign(source.maker,{state:'Offen',filled:4,order:null,
      position:{symbol:'SOL',side:'long',entry:85.02,qty:2,ts:source.asof-1}});
    await refresh();
    assert.match(section.textContent,/SOL LONG/);
    assert.match(section.textContent,/Einstieg 85,0200/);
    source.maker.state='Datenstopp';await refresh();
    assert.doesNotMatch(section.textContent,/SOL LONG/);
    source.maker.position.qty=0;await refresh();
    assert.match(section.textContent,/Maker Scalper · Kein bestätigter Stand/);
    source=null;await refresh();
    assert.doesNotMatch(section.textContent,/Freigabe|freigegeben/);
    source={...extended(),error:'Data unavailable'};await refresh();
    assert.match(section.textContent,/Keine aktuelle Entscheidung/);
    assert.doesNotMatch(section.textContent,/Freigabe|freigegeben/);
    source={...sample(),asof:source.asof};await refresh();
    assert.doesNotMatch(section.textContent,/Sentinel|24 h|Maker/);
    assert.match(section.textContent,/Orderflow/);
  }finally{destroy()}
});
