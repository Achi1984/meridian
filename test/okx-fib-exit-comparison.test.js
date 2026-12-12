import assert from 'node:assert/strict';
import test from 'node:test';
import {fib15mFillComparison, createFibComparison, createGridComparison, latestMatchedFibExit} from '../v11/okx-demo-report.js';

const demoTrade=(frame,bar,side,exit,id)=>({
  id,frame,bar,side,state:'closed',exit,afterFees:'0',demoNetUSDC:'0'
});
const paperTrade=(frame,bar,side,exit,state='closed')=>({frame,bar,side,exit,state,net:'0'});

test('latest Fib exit pair uses closed unique entries and keeps adverse direction for shorts',()=>{
  // Exit values from the public fib-demo.json at 9654e30cf69d95048dd3f32c1615c79e2313f0d4.
  const paper=[
    paperTrade('15m',1796001300000,'sell','60423.6'),
    paperTrade('15m',1796079600000,'buy','61821.4'),
    paperTrade('15m',1796091300000,'buy','59296.9')
  ];
  const demo=[
    demoTrade('15m',1796001300000,'sell','60496.7','MerFib15m1796001300000'),
    demoTrade('15m',1796079600000,'buy','59592','MerFib15m1796079600000')
  ];
  const matched=latestMatchedFibExit(paper,demo,'15m');
  assert.equal(matched.paperExit,61821.4);
  assert.equal(matched.demoFill,59592);
  assert.ok(matched.differenceBps<0);
  const short=latestMatchedFibExit(paper.slice(0,1),demo.slice(0,1),'15m');
  assert.ok(short.differenceBps<0);
  const thirty=latestMatchedFibExit(
    [paperTrade('30m',1796090400000,'buy','59248.4')],
    [demoTrade('30m',1796090400000,'buy','58774','MerFib30m1796090400000')],
    '30m');
  assert.equal(thirty.paperExit,59248.4);
  assert.equal(thirty.demoFill,58774);
  assert.ok(thirty.differenceBps<0);
});

test('Fib exit pairs stay unknown when either closed identity or exit price is invalid or ambiguous',()=>{
  const paper=paperTrade('15m',1,'buy','100');
  const demo=demoTrade('15m',1,'buy','99','unique');
  assert.equal(latestMatchedFibExit([{...paper,state:'open'}],[demo],'15m'),null);
  assert.equal(latestMatchedFibExit([paper],[{...demo,state:'filled'}],'15m'),null);
  assert.equal(latestMatchedFibExit([paper,paper],[demo],'15m'),null);
  assert.equal(latestMatchedFibExit([paper],[demo,{...demo,id:'duplicate'}],'15m'),null);
  assert.equal(latestMatchedFibExit([{...paper,exit:'invalid'}],[demo],'15m'),null);
  assert.equal(latestMatchedFibExit([paper],[{...demo,okxExitFill:{avgPx:'invalid'}}],'15m'),null);
});

test('Fibonacci card renders the latest matched closed exits despite a newer open signal',async t=>{
  class Element {
    children=[];
    classList={add:()=>{}};
    prepend(...items){this.children.unshift(...items);}
    addEventListener(name,fn){this[name]=fn;}
    dataset={};
    style={};
    isConnected=true;
    append(...items){this.children.push(...items);}
    replaceChildren(...items){this.children=items;}
    get textContent(){return this.children.map(item=>typeof item==='string'?item:item.textContent||'').join(' ');}
    set textContent(value){this.children=[String(value)];}
    getClientRects(){return[{}];}
    querySelectorAll(){return[];}
    querySelector(selector){return this.children.find(x => x?.className === selector.slice(1)) || null;}
    contains(){return false;}
    dispatchEvent(){return true;}
  }
  const report={
    asOf:Date.now(),
    frames:Object.fromEntries(['15m','30m','1H','4H'].map(frame=>[frame,{bar:1796109300000,signal:'wait'}])),
    paper:[
      paperTrade('15m',1796001300000,'sell','60423.6'),
      paperTrade('15m',1796079600000,'buy','61821.4'),
      paperTrade('15m',1796091300000,'buy','59296.9'),
      {...paperTrade('15m',1796109300000,'buy','', 'open'),entry:'60000',stop:'59000',target:'62000'},
      paperTrade('30m',1796090400000,'buy','59248.4')
    ],
    demo:[
      demoTrade('15m',1796001300000,'sell','60496.7','MerFib15m1796001300000'),
      demoTrade('15m',1796079600000,'buy','59592','MerFib15m1796079600000'),
      demoTrade('30m',1796090400000,'buy','58774','MerFib30m1796090400000')
    ],
    valuation:{price:'60000',closeMs:Date.now(),sizeBTC:'0.0001',feeRate:'0.0005'}
  };
  const originals={
    document:globalThis.document,fetch:globalThis.fetch,
    IntersectionObserver:globalThis.IntersectionObserver,setInterval:globalThis.setInterval
  };
  t.after(()=>{
    for(const [key,value] of Object.entries(originals)){
      if(value===undefined)delete globalThis[key];
      else globalThis[key]=value;
    }
  });
  globalThis.document={hidden:false,activeElement:null,createElement:()=>new Element()};
  globalThis.fetch=async()=>({ok:true,json:async()=>report});
  globalThis.IntersectionObserver=class {
    constructor(callback){this.callback=callback;}
    observe(target){this.callback([{isIntersecting:true,target}]);}
  };
  globalThis.setInterval=()=>0;
  const card=createFibComparison();
  await new Promise(resolve=>setImmediate(resolve));
  const text=card.textContent.replaceAll('\u00a0',' ');
  assert.match(text,/Fib 15 min · Nettovergleich/);
  const focused=createFibComparison(new Element());
  await new Promise(resolve=>setImmediate(resolve));
  assert.match(focused.textContent,/Belastungstest/);
  const account={equity:1000,fills:0};
  globalThis.fetch=async()=>({ok:true,json:async()=>({accounts:{fixed:account,adaptive:account,model:account},asOf:Date.now(),bars:2})});
  const grid=createGridComparison();
  grid.open=true;
  await grid.toggle();
  assert.match(grid.textContent,/bewertete Viertelstunden/);
  assert.doesNotMatch(grid.textContent,/Nettovergleich/);
  assert.match(text,/Paper-Ausstieg 61[ ]821,4 USD · bestätigter OKX-Demo-Fill 59[ ]592 USD/);
  assert.match(text,/Differenz -\d+,\d+ Basispunkte \(ungünstiger\)/);
  assert.match(text,/Paper-Ausstieg 59[ ]248,4 USD · bestätigter OKX-Demo-Fill 58[ ]774 USD/);
  assert.match(text,/Paper-Ausstieg · noch offen/);
  assert.match(text,/kein gemessener Trigger-\/Slippagegrund/);
  assert.doesNotMatch(text,/Paper-Ausstieg 59[ ]296,9 USD/);
});

test('Fib 15m totals recompute on close and wait for complete, unique evidence', () => {
  const paper = {frame:'15m', bar:1, side:'sell', state:'closed', net:'0.3'};
  const demo = {...paper, state:'filled', fill:100, exit:80, target:90, grossUSDC:0.2,
    demoNetUSDC:0.18, entryFeeUSDC:-0.01, exitFeeUSDC:-0.008, fundingUSDC:-0.002,
    okxExitTrigger:{state:'effective', actualSide:'tp'}};
  const report = {paper:[paper], demo:[demo], valuation:{sizeBTC:0.01, feeRate:0.01}};
  assert.equal(fib15mFillComparison(report).pairs, 0);
  demo.state = 'closed';
  const result = fib15mFillComparison(report);
  assert.equal(result.pairs, 1);
  assert.equal(result.paper, 0.3);
  assert.equal(result.demo, 0.18);
  assert.ok(Math.abs(result.stress - 0.079) < 1e-12);
  for (const damaged of [{fundingUSDC:null}, {okxExitTrigger:null}, {grossUSDC:' '}]) {
    assert.equal(fib15mFillComparison({...report, demo:[{...demo, ...damaged}]}).pairs, 0);
  }
  assert.equal(fib15mFillComparison({...report, demo:[demo, demo]}).pairs, 0);
});
