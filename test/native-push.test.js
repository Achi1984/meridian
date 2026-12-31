import test from 'node:test';
import assert from 'node:assert/strict';
import {generateKeyPairSync,verify} from 'node:crypto';
import {EventEmitter} from 'node:events';
import {config,providerToken,sendAPNS,eventPlan,preferences,nativePushRoute,dispatchNativePush} from '../native-push.js';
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
  assert.deepEqual(ids(eventPlan(sample(9.9),{liquidationPct:10},now)),['risk10:position:x']);
  assert.deepEqual(ids(eventPlan(sample(4.9),{liquidationPct:10,delivered:['risk10:position:x']},now)),['risk5:position:x']);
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
  const r=await dispatchNativePush(db,sample(4),{env,now:time,send:async()=>{throw Object.assign(Error('rejected'),{status:410})}});
  assert.equal(r.accepted,0);assert.equal(db.data.value.verifiedAt,undefined);assert.deepEqual(db.data.value.delivered,[]);
});

test('fixed runtime secret mount accepts a key without any raw PEM environment variable',()=>{
  const fileEnv={...env,MERIDIAN_APNS_PRIVATE_KEY:undefined,MERIDIAN_APNS_PRIVATE_KEY_PATH:'/run/secrets/meridian-apns.p8'};
  assert(config(fileEnv,{readKey:(path,encoding)=>{assert.equal(path,fileEnv.MERIDIAN_APNS_PRIVATE_KEY_PATH);assert.equal(encoding,'utf8');return env.MERIDIAN_APNS_PRIVATE_KEY}}));
  assert.equal(config(fileEnv,{readKey:()=>{throw Error('missing')}}),null);
  assert.equal(config({...fileEnv,MERIDIAN_APNS_PRIVATE_KEY_PATH:'/etc/passwd'},{readKey:()=>assert.fail()}),null);
});

const replacement='b'.repeat(64);
function scenario(initial={}){
  const db=pool();
  db.data.value=structuredClone(initial);
  const messages=[];
  let at=now;
  const request=(action,body,options={})=>nativePushRoute(
    {method:body?'POST':'GET'},'/api/private/native-push/'+action,db,async()=>body,
    {env,now:()=>at,send:async(c,t,e)=>messages.push({token:t,...e}),...options}
  );
  return {db,request,messages,advance:ms=>{at+=ms}};
}
test('token-scoped status survives relaunch and never inherits an old phone’s receipt',async()=>{
  const {request,db}=scenario({token,verifiedAt:now,delivered:['coverage']});
  assert.equal((await request('status'))[1].verified,true);
  assert.equal((await request('status',{token}))[1].verified,true);
  const previous=structuredClone(db.data.value);
  const [http,result]=await request('status',{token:replacement});
  assert.equal(http,200);
  assert.equal(result.verified,false);assert.equal(result.registered,false);
  assert.equal(result.activeElsewhere,true);
  assert.equal((await request('status',{token:'bad'}))[0],400);
  assert.deepEqual(db.data.value,previous);
  assert.equal(JSON.stringify(result).includes(token),false);
  assert.equal(JSON.stringify(result).includes(replacement),false);
});
test('new phone cannot replace the verified receiver before successful confirmation',async()=>{
  const {db,request,messages,advance}=scenario({token,verifiedAt:now,delivered:['coverage']});
  const body={token:replacement};
  assert.equal((await request('register',body))[1].activeElsewhere,true);
  assert.equal((await request('test',body))[0],202);
  assert.equal(messages[0].token,replacement);
  const code=messages[0].body.match(/Testcode: (\d{6})/)[1];
  advance(1000);
  const s=(await request('register',body))[1];
  assert.equal(s.testExpiresAt,now+600000);assert.equal(s.retryAt,now+60000);
  assert.equal(s.testExpiresAt,messages[0].expires);
  assert.equal((await request('status',{token}))[1].testExpiresAt,undefined);
  assert.equal((await request('confirm',{token,code}))[0],400);
  assert.equal((await request('confirm',{...body,code:'000000'}))[0],400);
  assert.equal(db.data.value.token,token);
  assert.deepEqual(db.data.value.delivered,['coverage']);
  const sends=[];
  await dispatchNativePush(db,sample(4),{env,now:time,send:async(c,t)=>sends.push(t)});
  assert.deepEqual(sends,[token]);
  const [status,answer]=await request('confirm',{...body,code});
  assert.equal(status,200);assert.equal(answer.verified,true);assert.equal(answer.activeElsewhere,false);
  assert.equal(answer.testExpiresAt,undefined);
  assert.equal(db.data.value.token,replacement);
  assert.equal(db.data.value.pending,undefined);
  assert.equal((await request('confirm',{...body,code}))[0],400);
  assert.equal((await request('unsubscribe',{token}))[0],409);
  await dispatchNativePush(db,sample(4),{env,now:()=>now+1000,send:async(c,t)=>sends.push(t)});
  assert.deepEqual(sends,[token,replacement]);
});
test('expired or cancelled tests never disturb a working subscription',async()=>{
  const original={token,verifiedAt:now};
  const {request,messages,advance,db}=scenario(original);
  const b={token:replacement};
  await request('register',b);await request('test',b);
  const code=messages[0].body.match(/Testcode: (\d{6})/)[1];
  advance(600000);
  const state=(await request('status',b))[1];
  assert.equal(state.testExpiresAt,undefined);assert.equal(state.retryAt,undefined);
  assert.equal((await request('confirm',{...b,code}))[0],400);
  assert.equal((await request('unsubscribe',b))[1].registered,false);
  assert.deepEqual(db.data.value,original);
  await request('register',b);
  assert.equal((await request('unsubscribe',{token}))[1].verified,false);
  assert.equal((await request('status',b))[1].verified,false);
  assert.equal((await request('status',b))[1].registered,true);
});
test('only allowlisted diagnostics leave APNs, retry status clears after a successful test',async()=>{
  for(const [status,reason,message,expected] of [
    [410,'Unregistered','','native_device_invalid'],[400,'BadDeviceToken','','native_device_invalid'],
    [403,'InvalidProviderToken','','native_provider_denied'],[400,'BadTopic','','native_provider_denied'],
    [429,'TooManyRequests','','native_provider_busy'],[503,'Shutdown','','native_provider_busy'],
    [0,'','apns_timeout','native_transport_failed'],[400,token,token,'native_test_failed']
  ]){
    const {db,request,advance}=scenario({token,verifiedAt:now});
    const options={send:async()=>{throw Object.assign(Error(message),{status,reason})}};
    assert.deepEqual(await request('test',{token},options),[503,{error:expected}]);
    const state=(await request('status',{token}))[1];
    assert.equal(state.deliveryError,expected);
    assert(!JSON.stringify(state).includes(token));
    assert.equal(state.verified,expected!=='native_device_invalid');
    assert.equal((await request('test',{token}))[0],429);
    advance(60000);
    assert.equal((await request('test',{token}))[0],202);
    assert.equal(db.data.value.deliveryError,undefined);
  }
});
test('payload or topic failures retain verification for the next new sample',async()=>{
  const {db,request}=scenario({token,verifiedAt:now});
  const reject=async()=>{throw Object.assign(Error('rejected'),{status:400,reason:'BadTopic'})};
  const r=await dispatchNativePush(db,sample(4),{env,send:reject,now:time});
  assert.equal(r.accepted,0);assert.equal(db.data.value.verifiedAt,now);
  assert.equal((await request('status',{token}))[1].deliveryError,'native_provider_denied');
  const next=await dispatchNativePush(db,sample(4,{checkedAt:new Date(now+1000).toISOString()}),{env,send:async()=>true,now:()=>now+1000});
  assert.equal(next.accepted,1);
  assert.equal((await request('status',{token}))[1].deliveryError,undefined);
});
test('transport binds a test to production APNs, uses its real expiry and discards provider bodies',async()=>{
  for(const [status,reason,code] of [[200,'',null],[400,'BadDeviceToken','native_device_invalid'],[400,token,'native_test_failed']]){
    let closed=false;
    const open=url=>{
      assert.equal(url,'https://api.push.apple.com');
      return Object.assign(new EventEmitter(),{
        destroy(){closed=true},
        request(headers){
          const req=new EventEmitter();
          req.end=body=>{
            queueMicrotask(()=>{
              assert.equal(headers[':path'],'/3/device/'+token);
              assert.equal(headers['apns-topic'],'at.meridianachi.mobile');
              assert.equal(headers['apns-push-type'],'alert');
              assert.equal(headers['apns-expiration'],String((now+600000)/1000));
              assert.equal(JSON.parse(body).aps.alert.body,'sample');
              req.emit('response',{':status':status});
              if(reason){
                const raw=Buffer.from(JSON.stringify({reason}));
                req.emit('data',raw.subarray(0,7));req.emit('data',raw.subarray(7));
              }
              req.emit('end');
            });
          };
          return req;
        }
      });
    };
    const call=sendAPNS(config(env),token,{id:'test',category:'coverage',body:'sample',expires:now+600000},{open,now:time});
    if(!code)assert.equal(await call,true);
    else await assert.rejects(call,error=>error.deliveryError===code&&!JSON.stringify(error).includes(token));
    assert(closed);
  }
});

test('native liquidation limit is strict, verified and device-bound',async()=>{
  const {request,db}=scenario({token,verifiedAt:now,pending:{token:replacement},delivered:['coverage']});
  assert.equal((await request('status',{token}))[1].liquidationPct,5);
  assert.equal((await request('threshold',{token:replacement,liquidationPct:2}))[0],409);
  for(const n of [null,0,11,'5',2.2,true])assert.equal((await request('threshold',{token,liquidationPct:n}))[0],400);
  for(let n=1;n<=10;n++){
    assert.equal((await request('threshold',{token,liquidationPct:n}))[1].liquidationPct,n);
    assert.equal((await request('status',{token}))[1].liquidationPct,n);
    assert.deepEqual(ids(eventPlan(sample(n),db.data.value,now)),[]);
    assert.deepEqual(ids(eventPlan(sample(n-0.01),db.data.value,now)),['risk'+n+':position:x']);
  }
  assert.deepEqual(db.data.value.delivered,['coverage']);
  assert.deepEqual(ids(eventPlan(sample(5),{},now)),[]);
  assert.deepEqual(ids(eventPlan(sample(2),{liquidationPct:8},now)),['risk5:position:x']);
  assert.deepEqual(ids(eventPlan(sample(2),{liquidationPct:3,delivered:['risk3:position:x']},now)),[]);
});

test('changing the threshold during a critical episode never sends a downgrade',()=>{
  const d={liquidationPct:8,delivered:['risk5:position:x']};
  for(const distance of [4,6,8]){
    const p=eventPlan(sample(distance),d,now);
    assert.deepEqual(ids(p),[]);
    d.delivered=[...p.delivered];
  }
  assert.deepEqual(ids(eventPlan(sample(7),d,now)),['risk8:position:x']);
});

test('threshold edits transfer delivery only for equal or weaker active levels',()=>{
  for(const [from,to,distance] of [[3,5,2],[5,8,6],[7,10,6],[2,9,1]]){
    const p=eventPlan(sample(distance),{liquidationPct:to,delivered:['risk'+from+':position:x']},now);
    assert.deepEqual(ids(p),[]);
    assert(p.delivered.has('risk'+to+':position:x'));
  }
  assert.deepEqual(ids(eventPlan(sample(2),{liquidationPct:3,delivered:['risk5:position:x']},now)),['risk3:position:x']);
  assert.deepEqual(ids(eventPlan(sample(6),{liquidationPct:8,delivered:['risk3:bot:x']},now)),['risk8:position:x']);
});
