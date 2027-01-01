import test from 'node:test';
import assert from 'node:assert/strict';
import {snapshotPositions,positionPlan} from '../native-position-events.js';
const now=Date.parse('2026-12-29T19:00:00Z');
const pos=(id,side='LONG',netSize=1)=>({source:'PIONEX_FUTURES_READ_API',positionId:id,side,netSize});
const sample=(positions,at=now,extra={})=>({source:'PIONEX_READ_API',readOnly:true,futuresPositionsComplete:true,positionsObservedAt:new Date(at).toISOString(),futuresPositions:positions,...extra});
test('first complete sample creates baseline, no new position alert',()=>{
 const r=positionPlan(null,sample([pos('private-id')]),now);
 assert.equal(r.events.length,0);assert.equal(r.baseline.keys.length,1);assert(!JSON.stringify(r.baseline).includes('private-id'));
});
test('new and missing positions detected in complete independent snapshot only',()=>{
 const baseline=snapshotPositions(sample([pos('old')],now-60000),now);
 const r=positionPlan(baseline,sample([pos('new')]),now);
 assert.deepEqual(r.events.map(e=>e.id),['position-open:'+now,'position-close:'+now]);
 assert(!JSON.stringify(r.events).includes('private-id'));
 assert.equal(positionPlan(r.baseline,sample([pos('new')]),now).events.length,0);
});
test('partial, malformed, missing IDs and duplicate identities do not imply closures',()=>{
 const baseline=snapshotPositions(sample([pos('old')],now-60000),now);
 for(const invalid of [sample([],now,{futuresPositionsComplete:false}),sample([pos('')]),sample([pos('x'),pos('x')]),sample([pos('x','LONG',null)])]){
  const r=positionPlan(baseline,invalid,now);assert.equal(r.events.length,0);assert.equal(r.baseline,baseline);
 }
});
test('long observation gaps or stale/out-of-order samples cannot claim transitions',()=>{
 const baseline=snapshotPositions(sample([pos('old')],now-46*60000),now-46*60000);
 assert.equal(positionPlan(baseline,sample([]),now).events.length,0);
 assert.equal(positionPlan(baseline,sample([],now-16*60000),now).baseline,baseline);
});
test('size updates are not mistaken for position openings, direction changes distinguished',()=>{
 const baseline=snapshotPositions(sample([pos('x','LONG',2)],now-60000),now);
 assert.equal(positionPlan(baseline,sample([pos('x','LONG',3)]),now).events.length,0);
 assert.equal(positionPlan(baseline,sample([pos('x','SHORT',-3)]),now).events.length,2);
});
