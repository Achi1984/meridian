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
  assert.match(details.children[1].children.map(n=>n.textContent).join(' '),/Wechselkurs veraltet: 1/);
  unlocked=false;
  chart.update(null,[]);
  assert.equal(details.hidden,true);
  assert.equal(details.open,false);
  assert.equal(details.children[1].children.length,0);
  assert.equal(details.children[0].textContent,'Lücken im Archiv');
});
