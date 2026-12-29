import test from 'node:test';
import assert from 'node:assert/strict';
import {generateKeyPairSync,verify} from 'node:crypto';
import {config,providerToken,eventPlan,preferences,nativePushRoute,dispatchNativePush} from '../native-push.js';
const now=Date.parse('2026-12-29T18:00:00Z');
const token='a'.repeat(64);
const {privateKey,publicKey}=generateKeyPairSync('ec',{namedCurve:'prime256v1'});
const env={MERIDIAN_APNS_ENABLED:'1',MERIDIAN_APNS_TEAM_ID:'A123456789',MERIDIAN_APNS_KEY_ID:'B123456789',MERIDIAN_APNS_PRIVATE_KEY:privateKey.export({format:'pem',type:'pkcs8'})};
const time=()=>now;
const sample=(distance,extra={})=>({checkedAt:new Date(now).toISOString(),coverageComplete:true,status:'OK',alerts:distance==null?[]:[{kind:'position',id:'x',distancePct:distance}],assessedKeys:['position:x'],...extra});
const ids=p=>p.pending.map(e=>e.id);
function pool(){
  const data={};
  return {data,async query(sql){if(sql.startsWith('SELECT value'))return {rows:[{value:data.value??{}}]};throw Error(sql)},async connect(){return {release(){},async query(sql,args){if(sql.startsWith('INSERT'))data.value??={};if(sql.startsWith('SELECT value'))return {rows:[{value:structuredClone(data.value)}]};if(sql.startsWith('UPDATE'))data.value=JSON.parse(args[1]);return {rows:[]}}}}};
}
test('APNs config is disabled by default; JWT is valid ES256 and cached',()=>{
  assert.equal(config({}),null);assert.equal(config({...env,MERIDIAN_APNS_PRIVATE_KEY:'bad'}),null);
  const c=config(env),jwt=providerToken(c,now),parts=jwt.split('.');
  assert.equal(parts.length,3);assert.equal(providerToken(c,now+60000),jwt);
  assert(verify('sha256',Buffer.from(parts.slice(0,2).join('.')),{key:publicKey,dsaEncoding:'ieee-p1363'},Buffer.from(parts[2],'base64url')));
  assert.equal(JSON.parse(Buffer.from(parts[1],'base64url')).iss,env.MERIDIAN_APNS_TEAM_ID);
});
test('10%, 5% escalation, exact boundary and deduplication',()=>{
  assert.deepEqual(ids(eventPlan(sample(10),{},now)),[]);
  assert.deepEqual(ids(eventPlan(sample(9.9),{},now)),['risk10:position:x']);
  assert.deepEqual(ids(eventPlan(sample(4.9),{delivered:['risk10:position:x']},now)),['risk5:position:x']);
  assert.deepEqual(ids(eventPlan(sample(4.9),{},now)),['risk5:position:x']);
  assert.deepEqual(ids(eventPlan(sample(4.9),{delivered:['risk10:position:x','risk5:position:x']},now)),[]);
});
test('partial coverage retains old alert, fresh complete recovery rearms; stale samples rejected',()=>{
  const d={delivered:['risk10:position:x']};
  const partial=eventPlan(sample(null,{coverageComplete:false,status:'UNAVAILABLE',assessedKeys:[]}),d,now);
  assert(partial.delivered.has('risk10:position:x'));assert.deepEqual(ids(partial),['coverage']);
  assert.equal(eventPlan(sample(null),d,now).delivered.size,0);
  assert.equal(eventPlan(sample(3),{},now+900001),null);
  assert.equal(eventPlan(sample(3),{lastCheck:now},now),null);
});
test('margin, coverage, stress and manual reference distinguished; no asset quantities in display',()=>{
  const p=eventPlan(sample(null,{coverageComplete:false,status:'PARTIAL',liteChange:{at:now,kind:'margin'},liteStress:{at:now,warnings:['y']},references:[{kind:'reference',id:'r',distancePct:9,expiresAt:now+60000}]}),{},now);
  assert.equal(p.pending.length,4);
  assert(p.pending.find(e=>e.id.startsWith('ref:')).body.includes('kein bestätigter'));
  assert.equal(preferences({liquidation:false,coverage:false,margin:false,position:false}).liquidation,true);
  assert.equal(preferences({position:false}).position,false);
});
test('registration, test receipt, verification and revocation keep legacy enabled',async()=>{
  const db=pool();let code,events=[];
  const request=(action,body={},opts={})=>nativePushRoute({method:action==='status'?'GET':'POST'},'/api/private/native-push/'+action,db,async()=>body,{env,now:time,send:async(c,t,e)=>{assert.equal(t,token);events.push(e);code=e.body.match(/Testcode: (\d{6})/)?.[1]},...opts});
  assert.equal((await request('register',{token}, {env:{}}))[0],503);
  assert.equal((await request('register',{token}))[1].verified,false);
  assert.equal((await dispatchNativePush(db,sample(4),{env,now:time,send:async()=>assert.fail()})).accepted,0);
  const start=await request('test',{token});
  assert.deepEqual(start,[202,{accepted:true,legacyEnabled:true}]);
  assert(code);assert(!JSON.stringify(start).includes(code));
  assert.equal((await request('test',{token}))[0],429);
  assert.equal((await request('confirm',{token,code:code==='000000'?'111111':'000000'}))[0],400);
  const confirm=await request('confirm',{token,code});
  assert.equal(confirm[1].verified,true);assert.equal(confirm[1].legacyEnabled,true);
  const p=await dispatchNativePush(db,sample(4),{env,now:time,send:async(c,t,e)=>events.push(e)});
  assert.equal(p.accepted,1);
  assert.equal((await dispatchNativePush(db,sample(4),{env,now:time,send:async()=>assert.fail()})).accepted,0);
  assert.equal((await request('unsubscribe',{token}))[1].registered,false);
});
test('provider rejection does not count as delivered and invalid token loses verification',async()=>{
  const db=pool(); db.data.value={token,verifiedAt:now};
  const r=await dispatchNativePush(db,sample(9),{env,now:time,send:async()=>{throw Object.assign(Error('rejected'),{status:410})}});
  assert.equal(r.accepted,0);assert.equal(db.data.value.verifiedAt,undefined);assert.deepEqual(db.data.value.delivered,[]);
});

test('fixed runtime secret mount accepts a key without any raw PEM environment variable',()=>{
  const fileEnv={...env,MERIDIAN_APNS_PRIVATE_KEY:undefined,MERIDIAN_APNS_PRIVATE_KEY_PATH:'/run/secrets/meridian-apns.p8'};
  assert(config(fileEnv,{readKey:(path,encoding)=>{assert.equal(path,fileEnv.MERIDIAN_APNS_PRIVATE_KEY_PATH);assert.equal(encoding,'utf8');return env.MERIDIAN_APNS_PRIVATE_KEY}}));
  assert.equal(config(fileEnv,{readKey:()=>{throw Error('missing')}}),null);
  assert.equal(config({...fileEnv,MERIDIAN_APNS_PRIVATE_KEY_PATH:'/etc/passwd'},{readKey:()=>assert.fail()}),null);
});
