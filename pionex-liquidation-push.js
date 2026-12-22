import {createHash, ECDH} from 'node:crypto';
import webpush from 'web-push';

const KEY_ROW = 'private.liquidation-push.vapid.v1';
const DEVICE_PREFIX = 'private.liquidation-push.device.';
const DEVICE_LIMIT = 12;
const MAX_AGE_MS = 15 * 60_000;
const DEVICE_QUERY = 'SELECT key FROM meridian_state WHERE starts_with(key, $1)';
const SUBJECT = 'https://achi1984.github.io/meridian/';
const ROUTE = '/api/private/liquidation-push/';

function validEndpoint(raw) {
  if (typeof raw !== 'string' || raw.length > 4096) return false;
  try {
    const url = new URL(raw);
    if (url.protocol !== 'https:' || url.username || url.password || url.port || url.hash ||
        url.href !== raw || url.pathname.length < 2) return false;
    return ['fcm.googleapis.com', 'updates.push.services.mozilla.com', 'web.push.apple.com'].includes(url.hostname)
      || url.hostname.endsWith('.push.apple.com');
  } catch {
    return false;
  }
}

function validKey(raw, length) {
  if (typeof raw !== 'string' || !/^[A-Za-z0-9_-]+$/.test(raw) || raw.length > 88) return false;
  const bytes = Buffer.from(raw, 'base64url');
  return bytes.length === length && bytes.toString('base64url') === raw;
}

export function normalizeSubscription(body) {
  if (!validEndpoint(body?.endpoint) || !validKey(body.keys?.auth, 16) ||
      !validKey(body.keys?.p256dh, 65)) return null;
  try {
    ECDH.convertKey(Buffer.from(body.keys.p256dh, 'base64url'), 'prime256v1');
  } catch {
    return null;
  }
  return {endpoint: body.endpoint, keys: {auth: body.keys.auth, p256dh: body.keys.p256dh}};
}

function deviceKey(endpoint) {
  return DEVICE_PREFIX + createHash('sha256').update(endpoint).digest('hex');
}

async function transaction(pool, fn) {
  const client = await pool.connect();
  try {
    await client.query('BEGIN');
    const result = await fn(client);
    await client.query('COMMIT');
    return result;
  } catch (error) {
    await client.query('ROLLBACK');
    throw error;
  } finally {
    client.release();
  }
}

async function applicationKeys(db) {
  let result = await db.query('SELECT value FROM meridian_state WHERE key=$1', [KEY_ROW]);
  if (result.rowCount) return result.rows[0].value;
  const keys = webpush.generateVAPIDKeys();
  await db.query('INSERT INTO meridian_state(key,value) VALUES($1,$2::jsonb) ON CONFLICT(key) DO NOTHING',
    [KEY_ROW, JSON.stringify(keys)]);
  result = await db.query('SELECT value FROM meridian_state WHERE key=$1', [KEY_ROW]);
  return result.rows[0].value;
}

async function subscribe(pool, subscription) {
  await applicationKeys(pool);
  return transaction(pool, async client => {
    // Registration and the device limit must agree across gateway replicas.
    await client.query('SELECT key FROM meridian_state WHERE key=$1 FOR UPDATE', [KEY_ROW]);
    const devices = await client.query(DEVICE_QUERY, [DEVICE_PREFIX]);
    const key = deviceKey(subscription.endpoint);
    if (!devices.rows.some(device => device.key === key) && devices.rowCount >= DEVICE_LIMIT) return false;
    await client.query(`INSERT INTO meridian_state(key,value) VALUES($1,jsonb_build_object('subscription',$2::jsonb))
      ON CONFLICT(key) DO UPDATE SET value=jsonb_set(meridian_state.value,'{subscription}',$2::jsonb),updated_at=now()`,
    [key, JSON.stringify(subscription)]);
    return true;
  });
}

// Call after the gateway's verified owner-bearer check. No share-token route exposes subscriptions.
export async function liquidationPushRoute(req, pathname, pool, readJsonBody) {
  try {
    if (!pool) return [503, {error: 'push_store_unavailable'}];
    if (req.method === 'GET' && pathname === ROUTE + 'key') {
      return [200, {publicKey: (await applicationKeys(pool)).publicKey}];
    }
    if (req.method !== 'POST' || ![ROUTE + 'subscribe', ROUTE + 'unsubscribe'].includes(pathname)) {
      return [404, {error: 'push_route_unavailable'}];
    }
    const body = await readJsonBody(req, 8192);
    if (pathname === ROUTE + 'unsubscribe') {
      if (!validEndpoint(body?.endpoint)) return [400, {error: 'invalid_subscription'}];
      await pool.query('DELETE FROM meridian_state WHERE key=$1', [deviceKey(body.endpoint)]);
      return [200, {ok: true}];
    }
    const subscription = normalizeSubscription(body);
    if (!subscription) return [400, {error: 'invalid_subscription'}];
    if (!await subscribe(pool, subscription)) return [409, {error: 'device_limit_reached'}];
    return [200, {ok: true}];
  } catch (error) {
    if (error?.code === 'BODY_TOO_LARGE') return [413, {error: 'request_body_too_large'}];
    if (error?.code === 'INVALID_JSON') return [400, {error: 'invalid_json'}];
    return [503, {error: 'push_store_unavailable'}];
  }
}

function referenceKey(row){return 'reference:'+row.id+':'+(row.confirmedAt??row.expiresAt);}

function comparisons(monitor,time){
  if(!Array.isArray(monitor.references))return [];
  return monitor.references.filter(r=>r?.kind==='reference' && typeof r.id==='string' &&
    Number.isFinite(r.distancePct) && Number.isFinite(r.expiresAt) && r.expiresAt>time);
}

export function deliveryPlan(device, monitor, time=Date.parse(monitor.checkedAt)) {
  const active = new Set(monitor.alerts.filter(alert => typeof alert.id === 'string' &&
    ['bot', 'position'].includes(alert.kind) && Number.isFinite(alert.distancePct) &&
    alert.distancePct < 10).map(alert => alert.kind + ':' + alert.id));
  const delivered = new Set(device.delivered || []);
  // A missing/unpriced row in a partial poll does not resolve an earlier alert.
  const assessed = new Set(monitor.assessedKeys || []);
  if(monitor.coverageComplete===false && ['PARTIAL','ALERT_PARTIAL','UNAVAILABLE'].includes(monitor.status))
    active.add('coverage:missing');
  for(const row of comparisons(monitor,time)){
    const id=referenceKey(row);
    assessed.add(id);
    if(row.distancePct<10)active.add(id);
  }
  const stress=monitor.liteStress;
  if(monitor.coverageComplete===false&&['PARTIAL','ALERT_PARTIAL'].includes(monitor.status)&&
      Number.isSafeInteger(stress?.at)&&stress.at<=time&&time-stress.at<900000&&
      Array.isArray(stress.tested)&&Array.isArray(stress.warnings)){
    if(Array.isArray(stress.reset))for(const id of stress.reset)assessed.add('stress:'+id);
    for(const id of stress.tested){
      if(typeof id!=='string'||!id)continue;
      assessed.add('stress:'+id);
      if(stress.warnings.includes(id))active.add('stress:'+id);
    }
  }
  const change=monitor.liteChange;
  if(Number.isSafeInteger(change?.at)&&['margin','investment'].includes(change.kind)&&
     change.at<=time&&time-change.at<900000&&monitor.coverageComplete===false)
    active.add('lite:'+change.at);
  for (const id of delivered) {
    if(id.startsWith('lite:')){
      if(!(Number(id.slice(5))+900000>time))delivered.delete(id);
      continue;
    }
    if(id.startsWith('reference:') && Array.isArray(monitor.references) &&
        !monitor.references.some(r=>r.expiresAt>time&&referenceKey(r)===id))delivered.delete(id);
    if (!active.has(id) && (monitor.coverageComplete || assessed.has(id))) delivered.delete(id);
  }
  return {send: [...active].some(id => !delivered.has(id)), delivered, active};
}

// Only bounded categories leave the process. Never log subscription data or response bodies.
export function pushFailure(error){
  if(error?.statusCode===400){
    let reason='';
    try{reason=JSON.parse(error.body).reason;}catch{}
    if(['BadWebPushRequest','BadWebPushTopic','BadTopic','BadTTL','BadTtl','BadPriority',
        'BadVapidJwt','BadVapidPublicKey','BadAuthorizationHeader','InvalidPushSubscription',
        'BadDeviceToken','BadJwtToken','BadUrgency','BadCryptoKey','BadContentEncoding',
        'BadEncryption','InvalidProviderToken','BadVapidSubject','BadVapidToken','BadToken',
        'BadPayload','InvalidRegistration','InvalidParameters','BadMessageId'].includes(reason))
      return 'HTTP_400_'+reason;
    if(/vapid|jwt|authorization/i.test(error.body))return 'HTTP_400_AUTH';
    if(/topic|urgency|ttl/i.test(error.body))return 'HTTP_400_HEADERS';
    if(/unregistered|registration|subscription|token/i.test(error.body))return 'HTTP_400_SUBSCRIPTION';
    if(/encrypt|content.encoding|payload/i.test(error.body))return 'HTTP_400_ENCODING';
  }
  if(Number.isInteger(error?.statusCode)&&error.statusCode>=400&&error.statusCode<=599)
    return 'HTTP_'+error.statusCode;
  const code=error?.code;
  if(['ENOTFOUND','ECONNRESET','EAI_AGAIN','ETIMEDOUT','ECONNREFUSED','ENETUNREACH',
      'EHOSTUNREACH','CERT_HAS_EXPIRED','ERR_INVALID_ARG_TYPE','ERR_INVALID_URL','42883',
      '42P01','42501','22P02','42703','23505','57014'].includes(code))return code;
  if(error?.message==='push_subscription_invalid')return 'SUBSCRIPTION';
  if(error?.message==='push_store_unavailable')return 'STORAGE';
  if(/vapid/i.test(error?.message??''))return 'VAPID_CONFIG';
  if(/timed out|timeout/i.test(error?.message??''))return 'TIMEOUT';
  return 'OTHER';
}

async function deliverDevice(pool, key, monitor, keys, send, now) {
  return transaction(pool, async db => {
    // Serialize only this device across sends and unsubscribe. A process crash after a push
    // can replay it; the static Web Push topic and notification tag collapse replacements.
    const {rows} = await db.query('SELECT value FROM meridian_state WHERE key=$1 FOR UPDATE', [key]);
    const device = rows[0]?.value;
    if (!device || Date.parse(monitor.checkedAt) <= (device.lastCheck || 0)) return;
    if (now() - Date.parse(monitor.checkedAt) > MAX_AGE_MS) return;
    const checkTime=now();
    const plan = deliveryPlan(device, monitor,checkTime);
    if (plan.send) {
      const subscription = normalizeSubscription(device.subscription);
      if (!subscription) throw Error('push_subscription_invalid');
      try {
        const newlyTriggered = monitor.alerts.filter(alert => {
          const id = alert.kind + ':' + alert.id;
          return plan.active.has(id) && !plan.delivered.has(id);
        }).sort((a, b) => a.distancePct - b.distancePct);
        // Confirmed alerts always take priority. Never mark an unsent comparison as delivered.
        const refs=comparisons(monitor,checkTime).filter(r=>r.distancePct<10&&!plan.delivered.has(referenceKey(r)))
          .sort((a,b)=>a.distancePct-b.distancePct);
        const first=newlyTriggered[0]??refs[0];
        if(first){
          const comparison=first.kind==='reference';
          const {symbol, direction, markPrice, liquidationPrice, distancePct} = first;
          const payload = comparison?{type:'manual-reference',symbol,direction,distancePct,
            referencePrice:first.referencePrice,expiresAt:first.expiresAt}:{type: 'liquidation-risk', symbol, direction, markPrice, liquidationPrice,
            distancePct, thresholdPct: monitor.thresholdPct ?? 10, count: newlyTriggered.length};
          await send(subscription, JSON.stringify(payload), {
            vapidDetails: {subject: SUBJECT, publicKey: keys.publicKey, privateKey: keys.privateKey},
            TTL: comparison?Math.min(900,Math.floor((first.expiresAt-checkTime)/1000)):900,
            urgency: 'high', topic: comparison?'meridian-reference':'meridian-liquidation', timeout: 5000
          });
          if(comparison)plan.delivered.add(referenceKey(first));
          else for (const id of plan.active) if(id.startsWith('bot:')||id.startsWith('position:'))plan.delivered.add(id);
        }
        if(plan.active.has('coverage:missing')&&!plan.delivered.has('coverage:missing')){
          await send(subscription,JSON.stringify({type:'coverage-missing'}),{
            vapidDetails:{subject:SUBJECT,publicKey:keys.publicKey,privateKey:keys.privateKey},
            TTL:900,urgency:'high',topic:'meridian-coverage',timeout:5000
          });
          plan.delivered.add('coverage:missing');
        }
        const pendingStress=[...plan.active].filter(k=>k.startsWith('stress:')&&!plan.delivered.has(k));
        if(pendingStress.length){
          const assumed=monitor.liteStress.assumed?.some(id=>pendingStress.includes('stress:'+id));
          await send(subscription,JSON.stringify({type:'lite-stress',...(assumed?{assumed:true}:{})}),{
            vapidDetails:{subject:SUBJECT,publicKey:keys.publicKey,privateKey:keys.privateKey},
            TTL:Math.ceil((monitor.liteStress.at+900000-checkTime)/1000),
            urgency:'high',topic:'meridian-stress',timeout:5000
          });
          for(const k of pendingStress)plan.delivered.add(k);
        }
        const changeId='lite:'+monitor.liteChange?.at;
        if(plan.active.has(changeId)&&!plan.delivered.has(changeId)){
          await send(subscription,JSON.stringify({type:'lite-change',kind:monitor.liteChange.kind}),{
            vapidDetails:{subject:SUBJECT,publicKey:keys.publicKey,privateKey:keys.privateKey},
            TTL:Math.ceil((monitor.liteChange.at+900000-checkTime)/1000),
            urgency:'high',topic:'meridian-lite',timeout:5000
          });
          plan.delivered.add(changeId);
        }
      } catch (error) {
        if ([404, 410].includes(error.statusCode)) {
          await db.query('DELETE FROM meridian_state WHERE key=$1', [key]);
          return;
        }
        // Persist observed recoveries/this sample's time. Keep unsent IDs eligible next cycle.
        if (!await saveDelivery(db, key, device, monitor, plan)) throw Error('push_store_unavailable');
        return pushFailure(error);
      }
    }
    await saveDelivery(db, key, device, monitor, plan);
    return true;
  });
}

async function saveDelivery(db, key, device, monitor, plan) {
  device.lastCheck = Date.parse(monitor.checkedAt);
  device.delivered = [...plan.delivered];
  const result = await db.query('UPDATE meridian_state SET value=$2::jsonb,updated_at=now() WHERE key=$1',
    [key, JSON.stringify(device)]);
  return result.rowCount === 1;
}

export async function dispatchLiquidationPush(pool, monitor, {now = Date.now, send = webpush.sendNotification.bind(webpush)} = {}) {
  const age = now() - Date.parse(monitor?.checkedAt);
  if (!pool || !Number.isFinite(age) || age < 0 || age > MAX_AGE_MS || !Array.isArray(monitor?.alerts)) return;
  const devices = await pool.query(DEVICE_QUERY, [DEVICE_PREFIX]);
  if (!devices.rowCount) return {registered:0};
  const keys = await applicationKeys(pool);
  // Sequential sends bound database connections and keep polling independent of client count.
  const failures=[];
  let accepted=0,compact=0;
  async function transmit(subscription,body,options){
    try{
      await send(subscription,body,options);
    }catch(error){
      // A definitive rejection only. Keep the same recipient, VAPID and encrypted payload.
      if(!['HTTP_400','HTTP_400_HEADERS','HTTP_400_BadWebPushTopic','HTTP_400_BadTopic',
           'HTTP_400_BadWebPushRequest','HTTP_400_BadUrgency','HTTP_400_BadPriority'].includes(pushFailure(error)))throw error;
      await send(subscription,body,{vapidDetails:options.vapidDetails,TTL:options.TTL,timeout:options.timeout});
      compact++;
    }
    accepted++;
  }
  for (const {key} of devices.rows) {
    try {
      const result=await deliverDevice(pool,key,monitor,keys,transmit,now);
      if(typeof result==='string')failures.push(result);
    } catch(error) {
      failures.push(pushFailure(error));
    }
  }
  if(failures.length)throw Object.assign(Error('push_delivery_incomplete'),
    {registered:devices.rowCount,failures,accepted,compact});
  return {registered:devices.rowCount,accepted,compact};
}
