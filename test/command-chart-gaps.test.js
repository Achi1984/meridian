import test from 'node:test';
import assert from 'node:assert/strict';
import {archiveGapSummary} from '../v11/command-chart.js';

const step=300000;
test('unrecorded slots, undiagnosed valuations and overlapping causes stay distinct',()=>{
  const rows=[
    [0,20],[step,null,['FX_STALE','FX_STALE','OKX_INCOMPLETE']],
    [step+1000,null,['FX_STALE']], [4*step,null], [5*step,null,['unexpected']],
    [6*step,22,null]
  ];
  const result=archiveGapSummary(rows,-2*step,8*step);
  assert.equal(result.missing,2);
  assert.equal(result.incomplete,3);
  assert.equal(result.unknown,2);
  assert.deepEqual([...result.counts],[['FX_STALE',1],['OKX_INCOMPLETE',1]]);
});
test('counts only the selected archive extent and treats a completed slot as valued',()=>{
  const rows=[[0,null,['FX_INVALID']],[step,null,['FX_STALE']],[step+1,0],[step+2,null],
    [2*step,null,{reason:'private text'}],[3*step,1]];
  assert.deepEqual(archiveGapSummary(rows,step,2*step),{
    missing:0,incomplete:1,unknown:1,counts:new Map()
  });
  assert.deepEqual(archiveGapSummary([],0,step),{missing:0,incomplete:0,unknown:0,counts:new Map()});
});

test('a null-only archive offers a diagnosis and locking clears its private text',async t=>{
  const {mountCommandChart}=await import('../v11/command-chart.js');
  const doc={hidden:false,createElement(){
    return {ownerDocument:doc,style:{},dataset:{},children:[],
      setAttribute(){},insertBefore(){},append(...nodes){this.children.push(...nodes);},
      replaceChildren(...nodes){this.children=nodes;}};
  }};
  t.mock.method(globalThis,'fetch',async()=>({ok:true,json:async()=>({private:true,points:[[step,null,['FX_STALE']]]})}));
  const observer=globalThis.ResizeObserver;
  globalThis.ResizeObserver=class{observe(){}disconnect(){}};
  t.after(()=>{if(observer)globalThis.ResizeObserver=observer;else delete globalThis.ResizeObserver;});
  let unlocked=true;
  const card=doc.createElement(),chart=mountCommandChart(card,doc.createElement(),doc.createElement(),
    {isUnlocked:()=>unlocked,getToken:()=>unlocked?'test':null},()=>step+1000);
  t.after(()=>chart.dispose());
  chart.update(null,[]);
  await new Promise(resolve=>setImmediate(resolve));
  const details=card.children.find(node=>node.className==='command-gap-diagnosis');
  assert.equal(details.hidden,false);
  assert.equal(details.children[0].textContent,'Archiv · 1 Intervall à 5 min betroffen');
  assert.match(details.children[1].children.map(n=>n.textContent).join(' '),/Wechselkurs veraltet: 1/);
  unlocked=false;
  chart.update(null,[]);
  assert.equal(details.hidden,true);
  assert.equal(details.open,false);
  assert.equal(details.children[1].children.length,0);
  assert.equal(details.children[0].textContent,'Lücken im Archiv');
});

test('mobile chart leaves separate runs unfilled across outages and inspects a gap without quoting a price',async t=>{
  const {mountCommandChart}=await import('../v11/command-chart.js');
  const strokes=[],fills=[],labels=[];
  let path=[],measurements=0,clearCount=0,transform;
  const ctx={
    setTransform(...args){transform=args;},clearRect(){clearCount++;},setLineDash(){},
    createLinearGradient:()=>({addColorStop(){}}),
    measureText(text){measurements++;return {width:String(text).length*6};},
    fillText:text=>labels.push(text),beginPath(){path=[];},
    moveTo(x,y){path.push([x,y]);},lineTo(x,y){path.push([x,y]);},
    closePath(){},arc(){},fill(){fills.push(path.slice());},stroke(){strokes.push(path.slice());}
  };
  const doc={hidden:false,defaultView:{devicePixelRatio:3},createElement(){
    return {ownerDocument:doc,style:{},dataset:{},children:[],clientWidth:320,getContext:()=>ctx,
      getBoundingClientRect:()=>({left:0}),setPointerCapture(){},setAttribute(){},insertBefore(){},
      append(...nodes){this.children.push(...nodes);},replaceChildren(...nodes){this.children=nodes;}};
  }};
  const start=Date.UTC(2026,11,1,6),end=start+86400000;
  const rows=[[start,100],[start+step,101],[start+2*step,null],[start+12*3600000,null,['LEDGER_PRICE_INCOMPLETE','FX_STALE','private-text']],[start+18*3600000,null],[end-step,104],[end,103]];
  t.mock.method(globalThis,'fetch',async()=>({ok:true,json:async()=>({private:true,points:rows})}));
  const observer=globalThis.ResizeObserver;
  globalThis.ResizeObserver=class{observe(){}disconnect(){}};
  t.after(()=>{if(observer)globalThis.ResizeObserver=observer;else delete globalThis.ResizeObserver;});
  const card=doc.createElement();
  const chart=mountCommandChart(card,doc.createElement(),doc.createElement(),
    {isUnlocked:()=>true,getToken:()=>'token'},()=>end);
  t.after(()=>chart.dispose());
  chart.update(null,[]);await new Promise(resolve=>setImmediate(resolve));
  const canvas=card.children.find(node=>node.className==='command-trend');
  const detail=card.children.find(node=>node.className==='command-detail');
  assert.match(detail.textContent,/1 Datenlücke in der Kurve/);
  const diagnosis=card.children.find(node=>node.className==='command-gap-diagnosis');
  assert.equal(diagnosis.children[0].textContent,'Archiv · 285 Intervalle à 5 min betroffen');
  assert.equal(canvas.width,960);
  assert.ok(labels.filter(label=>/^\d{2}:\d{2}$/.test(label)).length>=3);
  assert.ok(labels.includes('02.12.'));
  assert.equal(fills.filter(points=>points.length===4).length,2);
  for(const points of fills.filter(points=>points.length===4)){
    assert.ok(Math.max(...points.map(p=>p[0]))-Math.min(...points.map(p=>p[0]))<10);
  }
  const firstLayout=measurements,firstClear=clearCount;
  let pixelWidth=canvas.width,allocations=0;
  Object.defineProperty(canvas,'width',{get(){return pixelWidth;},set(width){allocations++;pixelWidth=width;}});
  canvas.onpointerdown({clientX:160,pointerId:1});
  assert.match(detail.textContent,/Wien · Datenlücke · Kein Archiveintrag im 5-Minuten-Intervall/);assert.doesNotMatch(detail.textContent,/USD/);
  canvas.onkeydown({key:'ArrowRight',preventDefault(){}});
  assert.match(detail.textContent,/06:55 Wien · USD/);
  assert.equal(measurements,firstLayout);
  assert.equal(allocations,0);assert.equal(clearCount,firstClear+2);
  canvas.clientWidth=390;doc.defaultView.devicePixelRatio=2;
  chart.update(null,[]);
  assert.ok(measurements>firstLayout);assert.equal(allocations,1);assert.equal(canvas.width,780);
  assert.equal(canvas.height,408);assert.deepEqual(transform,[2,0,0,2,0,0]);

  const plotLeft=strokes.find(path=>path.length===2&&path[0][1]===path[1][1])[0][0];
  const tap=hours=>canvas.onpointerdown({clientX:plotLeft+(384-plotLeft)*hours/24,pointerId:1});
  tap(12);
  assert.match(detail.textContent,/Bewertung unvollständig · Ledger-Kurse unvollständig, Wechselkurs veraltet/);
  assert.doesNotMatch(detail.textContent,/private-text|USD/);
  tap(18);
  assert.match(detail.textContent,/Bewertung unvollständig · Ursache unbekannt/);

  // A live valuation following the last archived row cannot prove absent archive slots.
  const newerCard=doc.createElement();
  rows.splice(3);
  const newerChart=mountCommandChart(newerCard,doc.createElement(),doc.createElement(),
    {isUnlocked:()=>true,getToken:()=>'token'},()=>end);
  t.after(()=>newerChart.dispose());
  newerChart.update(106,[]);await new Promise(resolve=>setImmediate(resolve));
  newerCard.children.find(node=>node.className==='command-trend').onpointerdown({clientX:160,pointerId:1});
  assert.match(newerCard.children.find(node=>node.className==='command-detail').textContent,/Wien · Datenlücke$/);
});
