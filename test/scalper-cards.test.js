import test from 'node:test';
import assert from 'node:assert/strict';
import {scalperSnapshot,scalperHealth,scalperGapLabel} from '../v11/scalper-cards.js';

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
