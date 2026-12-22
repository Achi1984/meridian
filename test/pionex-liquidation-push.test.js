import test from 'node:test';
import assert from 'node:assert/strict';
import {createECDH, randomBytes} from 'node:crypto';
import webpush from 'web-push';
import {normalizeSubscription, deliveryPlan, dispatchLiquidationPush, liquidationPushRoute} from '../pionex-liquidation-push.js';

const recipient = createECDH('prime256v1');
const subscription = {
  endpoint: 'https://web.push.apple.com/example',
  keys: {auth: randomBytes(16).toString('base64url'), p256dh: recipient.generateKeys().toString('base64url')}
};
const alert = {kind: 'bot', id: 'a', symbol: 'BTC_USDT', direction: 'LONG', markPrice: 100, liquidationPrice: 90.05, distancePct: 9.95};
const now = Date.parse('2026-12-04T12:00:00Z');
const monitor = {alerts: [alert], checkedAt: new Date(now).toISOString(), assessedKeys: ['bot:a'], coverageComplete: false};

test('accepts a browser subscription and rejects arbitrary destinations and invalid key material', () => {
  assert.deepEqual(normalizeSubscription({...subscription, extra: 1}), subscription);
  for (const endpoint of ['http://web.push.apple.com/x', 'https://fcm.googleapis.com.attacker.test/x',
    'https://updates.push.services.mozilla.com:8443/x', 'https://a:b@web.push.apple.com/x',
    'https://127.0.0.1/x', 'https://web.push.apple.com/x#fragment']) {
    assert.equal(normalizeSubscription({...subscription, endpoint}), null);
  }
  assert.equal(normalizeSubscription({...subscription, keys: {...subscription.keys, auth:'x'}}), null);
  assert.equal(normalizeSubscription({...subscription, keys: {...subscription.keys, p256dh:Buffer.alloc(65,1).toString('base64url')}}), null);
});

test('one alert per threshold crossing; a partial check rearms only a verified recovery', () => {
  assert.equal(deliveryPlan({}, monitor).send, true);
  assert.equal(deliveryPlan({delivered: ['bot:a']}, monitor).send, false);
  assert.deepEqual([...deliveryPlan({delivered: ['bot:a','bot:b']}, {...monitor, alerts: []}).delivered], ['bot:b']);
  assert.deepEqual([...deliveryPlan({delivered: ['bot:b']}, {...monitor, coverageComplete: true, alerts: []}).delivered], []);
  assert.equal(deliveryPlan({}, {...monitor, alerts: [{...alert, distancePct: 10}]}).send, false);
  assert.equal(deliveryPlan({}, {...monitor, alerts: [{...alert, distancePct: -2}]}).send, true);
});

function enrolledDevice() {
  const values = {device: {subscription}};
  const keys = webpush.generateVAPIDKeys();
  const client = {
    connect: async () => client,
    release: () => {},
    async query(sql, params = []) {
      if (/^(BEGIN|COMMIT|ROLLBACK)$/.test(sql)) return {};
      if (sql.includes('starts_with')) return {rows: Object.keys(values).map(key=>({key})), rowCount:Object.keys(values).length};
      if (sql.startsWith('SELECT value')) {
        const value = params[0] === 'device' ? values.device : keys;
        return {rows: value ? [{value:structuredClone(value)}] : [], rowCount:value ? 1 : 0};
      }
      if (sql.startsWith('UPDATE meridian_state')) values[params[0]] = JSON.parse(params[1]);
      else if (sql.startsWith('DELETE FROM meridian_state')) delete values[params[0]];
      else throw Error('unexpected query: ' + sql);
      return {rowCount:1};
    }
  };
  return {client, values};
}

test('encrypted generic push retries after transient failure, dedupes across instances and rejects stale observations', async () => {
  const {client, values} = enrolledDevice();
  let requests = 0;
  const send = async (target, payload, options) => {
    const req = webpush.generateRequestDetails(target, payload, options);
    assert.deepEqual(JSON.parse(payload), {type:'liquidation-risk', symbol:'BTC_USDT', direction:'LONG', markPrice:100, liquidationPrice:90.05, distancePct:9.95, thresholdPct:10, count:1});
    assert.equal(req.headers['Content-Encoding'], 'aes128gcm');
    assert.match(req.headers.Authorization, /^vapid /);
    if (++requests === 1) throw Object.assign(Error('upstream'), {statusCode:503});
  };
  async function check(offset, extra={}) {
    const time = now+offset;
    return dispatchLiquidationPush(client, {...monitor,checkedAt:new Date(time).toISOString(), ...extra}, {now:()=>time,send});
  }
  await assert.rejects(check(0), /push_delivery_incomplete/);
  assert.deepEqual(values.device.delivered, []);
  await check(60_000);
  await check(61_000);
  await check(30_000, {alerts:[]});
  assert.equal(requests, 2);
  assert.deepEqual(values.device.delivered, ['bot:a']);
  await check(62_000, {alerts:[]});
  await check(63_000);
  assert.equal(requests, 3);
  await dispatchLiquidationPush(client, monitor, {now:()=>now+3_600_000,send});
  assert.equal(requests,3);
});

test('expired subscription is removed; key endpoint only returns public VAPID key', async () => {
  const {client, values} = enrolledDevice();
  await dispatchLiquidationPush(client, monitor, {now:()=>now,send:async()=>{throw Object.assign(Error('gone'),{statusCode:410});}});
  assert.equal(values.device,undefined);
  const [status,data]=await liquidationPushRoute({method:'GET'},'/api/private/liquidation-push/key',client);
  assert.equal(status,200);
  assert.deepEqual(Object.keys(data),['publicKey']);
});

test('manual comparisons are separate from confirmed alerts and expire independently',async()=>{
  const {client}=enrolledDevice(), sent=[];
  const ref={kind:'reference',id:'a',symbol:'ETH_USDT_PERP',direction:'LONG',referencePrice:91,
    distancePct:9,expiresAt:now+600000};
  for(const offset of [0,60000,120000]){
    await dispatchLiquidationPush(client,{...monitor,references:[ref],checkedAt:new Date(now+offset).toISOString()},
      {now:()=>now+offset,send:async(_,payload)=>sent.push(JSON.parse(payload))});
  }
  assert.deepEqual(sent.map(x=>x.type),['liquidation-risk','manual-reference']);
  assert.equal(sent[1].liquidationPrice,undefined);
  assert.equal(deliveryPlan({}, {...monitor,alerts:[],references:[ref]},ref.expiresAt).send,false);
});

test('renewed manual threshold can trigger even on partial coverage',()=>{
  const ref={kind:'reference',id:'a',confirmedAt:'new',distancePct:5,expiresAt:now+1000};
  const plan=deliveryPlan({delivered:['reference:a:old']},{...monitor,alerts:[],references:[ref]},now);
  assert.equal(plan.send,true);
  assert.equal(plan.delivered.size,0);
});

test('coverage gap notifies once, confirmed breaches take precedence and verified recovery rearms',async()=>{
  const {client}=enrolledDevice(), sent=[];
  for(const [i,status] of ['ALERT_PARTIAL','PARTIAL','PARTIAL','OK','PARTIAL'].entries()){
    const time=now+i*60000;
    const r=await dispatchLiquidationPush(client,{...monitor,status,alerts:i===0?[alert]:[],
      coverageComplete:status==='OK',checkedAt:new Date(time).toISOString()},
      {now:()=>time,send:async(_,payload)=>sent.push(JSON.parse(payload))});
    assert.equal(r.registered,1);
  }
  assert.deepEqual(sent.map(x=>x.type),['liquidation-risk','coverage-missing','coverage-missing']);
  assert.deepEqual(Object.keys(sent[1]),['type']);
});

test('delivery error retains only device count and bounded diagnostic',async()=>{
  const {client}=enrolledDevice();
  await assert.rejects(dispatchLiquidationPush(client,monitor,{now:()=>now,
    send:async()=>{throw Object.assign(Error('never log this endpoint'),{statusCode:503});}}),
    error=>error.registered===1 && error.failures.join() ==='HTTP_503' && !JSON.stringify(error).includes('endpoint'));
});

test('definitive optional header rejection retries only with original recipient, VAPID and expiry',async()=>{
  const {client}=enrolledDevice(),attempts=[];
  const result=await dispatchLiquidationPush(client,monitor,{now:()=>now,send:async(target,body,options)=>{
    attempts.push({target,body,options});
    if(options.topic)throw Object.assign(Error('rejected'),{statusCode:400,body:'{"reason":"BadTopic"}'});
  }});
  assert.equal(attempts.length,2);
  assert.deepEqual(result,{registered:1,accepted:1,compact:1});
  assert.deepEqual(attempts[0].target,attempts[1].target);
  assert.equal(attempts[0].body,attempts[1].body);
  const {topic,urgency,...rest}=attempts[0].options;
  assert.deepEqual(attempts[1].options,rest);
});

test('registration rejection never retries or exposes provider text',async()=>{
  const {client}=enrolledDevice();
  let called=0;
  await assert.rejects(dispatchLiquidationPush(client,monitor,{now:()=>now,send:async()=>{
    called++;
    throw Object.assign(Error('rejected'),{statusCode:400,body:'unknown registration secret'});
  }}),e=>e.failures.join()==='HTTP_400_SUBSCRIPTION'&&e.accepted===0&&!JSON.stringify(e).includes('secret'));
  assert.equal(called,1);
});

test('margin notices deduplicate independently of a breach and ongoing gap',async()=>{
  const {client}=enrolledDevice(), sent=[];
  for(const i of [0,1,2,3]){
    const time=now+i*60000;
    await dispatchLiquidationPush(client,{...monitor,status:'ALERT_PARTIAL',
      liteChange:i===1?undefined:{at:i===3?time:now,kind:'margin'},checkedAt:new Date(time).toISOString()},
      {now:()=>time,send:async(_,payload)=>sent.push(JSON.parse(payload))});
  }
  assert.deepEqual(sent.map(x=>x.type),['liquidation-risk','coverage-missing','lite-change','lite-change']);
  assert.deepEqual(sent[2],{type:'lite-change',kind:'margin'});
});

test('stress push excludes order data, survives gaps, rearms after a tested recovery',async()=>{
  const {client}=enrolledDevice(), sent=[];
  for(const i of [0,1,2,3,4]){
    const time=now+i*60000;
    await dispatchLiquidationPush(client,{...monitor,status:'ALERT_PARTIAL',
      liteStress:{at:time,tested:i===1?[]:['X'],warnings:i===3?[]:['X']},checkedAt:new Date(time).toISOString()},
      {now:()=>time,send:async(_,payload)=>sent.push(JSON.parse(payload))});
  }
  assert.deepEqual(sent.map(x=>x.type),['liquidation-risk','coverage-missing','lite-stress','lite-stress']);
  assert.deepEqual(sent[2],{type:'lite-stress'});
  assert.equal(deliveryPlan({delivered:['bot:a']},{...monitor,
    liteStress:{at:now-900000,tested:['X'],warnings:['X']}},now).send,false);
});

test('stress push flags assumed unit without including the order identifier',async()=>{
  const {client}=enrolledDevice(), sent=[];
  await dispatchLiquidationPush(client,{...monitor,status:'PARTIAL',alerts:[],
    liteStress:{at:now,tested:['private'],warnings:['private'],assumed:['private']}},
    {now:()=>now,send:async(_,payload)=>sent.push(JSON.parse(payload))});
  assert.deepEqual(sent.at(-1),{type:'lite-stress',assumed:true});
});
