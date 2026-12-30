import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {epoch,isReportingTimestamp,isLegacyResearchTimestamp} from './catalog.js';
const CUTOVER=Date.UTC(2027,0,1),before=CUTOVER-60001,after=CUTOVER+3600000;
test('ordinary future tolerance also applies at year change',()=>{
 assert.equal(isReportingTimestamp(CUTOVER,before),false);
 assert.equal(isReportingTimestamp(CUTOVER-1,before),true);
 assert.equal(isReportingTimestamp(CUTOVER,CUTOVER),true);
 assert.equal(isReportingTimestamp(after,after),true);
});
test('existing bad timestamps and future tolerance still enforced',()=>{
 assert.equal(isReportingTimestamp(after+60001,after),false);
 assert.equal(isReportingTimestamp(Date.UTC(2019,11,31),after),false);
 assert.equal(isReportingTimestamp(NaN,after),false);
 assert.equal(isReportingTimestamp(after,NaN),false);
});
test('research feed accepts current dates across years, rejects future',()=>{
 assert.equal(isLegacyResearchTimestamp(CUTOVER-1,after),true);
 assert.equal(isLegacyResearchTimestamp(CUTOVER,after),true);
 assert.equal(isLegacyResearchTimestamp(after+60001,after),false);
});
test('epoch uses current clock and accepts operational 2027, not future',()=>{
 const original=Date.now;
 try{
  Date.now=()=>before;assert.throws(()=>epoch('2027-01-01T00:00:00Z'));
  Date.now=()=>after;assert.equal(epoch('2027-01-01T00:00:00Z'),CUTOVER);
  assert.throws(()=>epoch('2027-01-01T02:00:00Z'));
 }finally{Date.now=original}
});
test('page retains real access verification and lock handlers, no calendar login block',()=>{
 const html=readFileSync(new URL('./index.html',import.meta.url),'utf8');
 assert.match(html,/const unlocked=\(\)=>access\.isUnlocked\(\)/);
 assert.match(html,/const result=await access\.verify\(v\)/);
 assert.match(html,/if\(result!=='unlocked'\)/);
 assert.match(html,/pagehide',\(\)=>access\.lock\(\)/);
 assert.match(html,/access\.registerReader\(clear\)/);
 assert.match(html,/isLegacyResearchTimestamp\(time\(r\.research\.as_of\)\)/);
 assert.doesNotMatch(html,/2027 gesperrt|Date\.now\(\)>=limit/);
});
