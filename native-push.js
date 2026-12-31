import {createHash, createPrivateKey, randomInt, sign, timingSafeEqual} from 'node:crypto';
import {connect} from 'node:http2';
import {readFileSync} from 'node:fs';

const KEY='private.native-push.ios.v1';
const MAX_AGE=15*60_000;
const TEST_TTL=10*60_000, TEST_INTERVAL=60_000;
const TOPIC='at.meridianachi.mobile';
const PREFIX='/api/private/native-push/';
export const categories=Object.freeze(['liquidation','coverage','margin','position','paper','market']);
const mandatory=new Set(['liquidation','coverage','margin']);
const digest=value=>createHash('sha256').update(value).digest('hex');
const validToken=value=>typeof value==='string'&&/^[a-f0-9]{32,512}$/.test(value)&&value.length%2===0;
const json=(value)=>JSON.stringify(value);
export function preferences(value={}){
  return Object.fromEntries(categories.map(k=>[k,mandatory.has(k)||value?.[k]!==false]));
}
export function config(env=process.env,{readKey=readFileSync}={}) {
  if(env.MERIDIAN_APNS_ENABLED!=='1')return null;
  const {MERIDIAN_APNS_TEAM_ID:team,MERIDIAN_APNS_KEY_ID:kid,MERIDIAN_APNS_PRIVATE_KEY:configuredPEM,MERIDIAN_APNS_PRIVATE_KEY_PATH:keyPath}=env;
  if(!/^[A-Z0-9]{10}$/.test(team??'')||!/^[A-Z0-9]{10}$/.test(kid??'') )return null;
  try {
    // Northflank mounts this app-specific secret file at runtime, never in the image.
    const pem=keyPath==='/run/secrets/meridian-apns.p8'?readKey(keyPath,'utf8'):configuredPEM;
    if(typeof pem!=='string'||!pem)return null;
    const key=createPrivateKey(pem.replace(/\\n/g,'\n'));
    if(key.asymmetricKeyType!=='ec'||key.asymmetricKeyDetails?.namedCurve!=='prime256v1')return null;
    return {team,kid,key};
  } catch{return null}
}
let jwtCache;
export function providerToken(c,now=Date.now()){
  const time=Math.floor(now/1000);
  const identity=digest(c.key.export({type:'pkcs8',format:'der'}));
  if(jwtCache?.identity===identity&&jwtCache.team===c.team&&jwtCache.kid===c.kid&&time-jwtCache.time>=0&&time-jwtCache.time<2700)return jwtCache.token;
  const encode=v=>Buffer.from(json(v)).toString('base64url');
  const input=encode({alg:'ES256',kid:c.kid})+'.'+encode({iss:c.team,iat:time});
  const token=input+'.'+sign('sha256',Buffer.from(input),{key:c.key,dsaEncoding:'ieee-p1363'}).toString('base64url');
  jwtCache={identity,team:c.team,kid:c.kid,time,token};
  return token;
}
// Never forward the APNs response, tokens, or provider diagnostics to callers.
const deliveryErrors=new Set(['native_device_invalid','native_provider_denied','native_provider_busy','native_transport_failed','native_test_failed']);
function failureCode(error){
  if(deliveryErrors.has(error?.deliveryError))return error.deliveryError;
  if(error?.status===410||error?.reason==='BadDeviceToken'||error?.reason==='DeviceTokenNotForTopic')return 'native_device_invalid';
  if(error?.status===403||['BadTopic','TopicDisallowed','MissingTopic'].includes(error?.reason))return 'native_provider_denied';
  if(error?.status===429||error?.status>=500)return 'native_provider_busy';
  if(['apns_transport','apns_timeout'].includes(error?.message))return 'native_transport_failed';
  return 'native_test_failed';
}
function failed(device,error){
  device.deliveryError=failureCode(error);
  if(device.deliveryError==='native_device_invalid'){
    delete device.verifiedAt;
    delete device.challenge;
  }
  return device.deliveryError;
}
export async function sendAPNS(c,token,event,{now=Date.now,open=connect}={}){
  if(!validToken(token))throw Error('invalid_device');
  // TestFlight uses the production APNs environment. No private position/price data in alerts.
  const body=json({aps:{alert:{title:event.title,body:event.body},sound:'default',
    'thread-id':'meridian-'+event.category},category:event.category,eventId:digest(event.id).slice(0,32)});
  const client=open('https://api.push.apple.com');
  return new Promise((resolve,reject)=>{
    let settled=false;
    const finish=(error,value)=>{if(settled)return;settled=true;clearTimeout(timer);client.destroy();error?reject(error):resolve(value)};
    const timer=setTimeout(()=>finish(Error('apns_timeout')),7000);
    client.on('error',()=>finish(Error('apns_transport')));
    try{
      const req=client.request({':method':'POST',':path':'/3/device/'+token,
        authorization:'bearer '+providerToken(c,now()),'apns-topic':TOPIC,
        'apns-push-type':'alert','apns-priority':'10','apns-expiration':String(Math.floor((event.expires??(now()+MAX_AGE))/1000)),
        'apns-collapse-id':digest(event.id).slice(0,64),'content-type':'application/json'});
      let status, errorBody='';
      req.on('response',headers=>{status=headers[':status']});
      req.on('data',chunk=>{
        if(status!==200&&errorBody.length<1024)errorBody+=chunk.toString('utf8',0,1024-errorBody.length);
      });
      req.on('error',()=>finish(Error('apns_transport')));
      req.on('end',()=>{
        if(status===200)return finish(null,true);
        let reason;
        try{reason=JSON.parse(errorBody).reason}catch{}
        finish(Object.assign(Error('apns_rejected'),{status,deliveryError:failureCode({status,reason})}));
      });
      req.end(body);
    }catch{finish(Error('apns_transport'))}
  });
}
function event(id,category,title,body){return {id,category,title,body}}
const validLimit=n=>Number.isInteger(n)&&n>=1&&n<=10;
const limitFor=d=>validLimit(d.liquidationPct)?d.liquidationPct:5;
export function eventPlan(monitor,device,now=Date.now()){
  const checked=Date.parse(monitor?.checkedAt);
  if(!Number.isFinite(checked)||checked>now||now-checked>MAX_AGE||!Array.isArray(monitor?.alerts)||checked<=(device.lastCheck??0))return null;
  const active=new Map();
  const add=(...args)=>{const item=event(...args);active.set(item.id,item)};
  const limit=limitFor(device);
  const assessed=new Set(monitor.assessedKeys??[]);
  for(const a of monitor.alerts){
    if(!['bot','position'].includes(a?.kind)||typeof a.id!=='string'||!Number.isFinite(a.distancePct)||a.distancePct>=10)continue;
    const id=a.kind+':'+a.id;
    assessed.add(id);
    if(a.distancePct>=limit)continue;
    if(limit>5)add('risk'+limit+':'+id,'liquidation','Meridian · Liquidationswarnung','Bestätigter Abstand unter '+limit+' %. Bitte Position direkt prüfen.');
    const critical=Math.min(limit,5);
    if(a.distancePct<critical)add('risk'+critical+':'+id,'liquidation','Meridian · Kritischer Liquidationsabstand','Bestätigter Abstand unter '+critical+' %. Bitte Position direkt prüfen.');
  }
  if(monitor.coverageComplete===false&&['PARTIAL','ALERT_PARTIAL','UNAVAILABLE'].includes(monitor.status))
    add('coverage','coverage','Meridian · Datenabdeckung eingeschränkt','Liquidationsabstand nicht vollständig bestätigt. Bitte Pionex prüfen.');
  for(const r of Array.isArray(monitor.references)?monitor.references:[]){
    if(r?.kind==='reference'&&typeof r.id==='string'&&Number.isFinite(r.distancePct)&&Number.isFinite(r.expiresAt)&&r.expiresAt>now&&r.distancePct<10)
      add('ref:'+r.id+':'+(r.confirmedAt??r.expiresAt),'liquidation','Meridian · Manueller Vergleich','Referenz unterschritten; kein bestätigter Liquidationspreis. Bitte Pionex prüfen.');
  }
  const stress=monitor.liteStress,change=monitor.liteChange;
  if(monitor.coverageComplete===false&&Number.isSafeInteger(stress?.at)&&stress.at<=now&&now-stress.at<MAX_AGE&&Array.isArray(stress.warnings)&&stress.warnings.length)
    for(const id of stress.warnings.filter(id=>typeof id==='string'&&id))add('stress:'+id,'margin','Meridian · Futures Lite Risikohinweis','Modell-Stresstest, kein bestätigter Liquidationsabstand.');
  if(monitor.coverageComplete===false&&Number.isSafeInteger(change?.at)&&change.at<=now&&now-change.at<MAX_AGE&&['margin','investment'].includes(change.kind))
    add('change:'+change.at,'margin','Meridian · Futures Lite Änderung','Einsatz oder Margin geändert. Liquidationsabstand bitte direkt prüfen.');
  const delivered=new Set(device.delivered??[]);
  // Transfer delivery across threshold edits only for the same assessed
  // position and equal or weaker active levels. A tighter crossing still alerts.
  const prior=new Map();
  for(const id of delivered){
    const match=/^risk(10|[1-9]):(.+)$/.exec(id);
    if(match)prior.set(match[2],Math.min(prior.get(match[2])??11,Number(match[1])));
  }
  for(const id of active.keys()){
    const match=/^risk(10|[1-9]):(.+)$/.exec(id);
    if(match&&prior.get(match[2])<=Number(match[1]))delivered.add(id);
  }
  for(const id of delivered){
    if(active.has(id))continue;
    if(id.startsWith('change:')||id.startsWith('ref:')){delivered.delete(id);continue}
    const risk=/^risk(?:10|[1-9]):(.+)$/.exec(id);
    if(monitor.coverageComplete===true||risk&&assessed.has(risk[1]))delivered.delete(id);
    // Missing positions in partial polls never prove recovery.
  }
  const prefs=preferences(device.preferences);
  const pending=[...active.values()].filter(e=>prefs[e.category]&&!delivered.has(e.id));
  // Critical threshold replaces the warning at the same sample, but escalation can still trigger later.
  const urgent=new Set(pending.filter(e=>e.id.startsWith('risk5:')).map(e=>e.id.slice(6)));
  return {checked,delivered,pending:pending.filter(e=>limit<=5||!e.id.startsWith('risk'+limit+':')||!urgent.has(e.id.slice(e.id.indexOf(':')+1)))};
}
async function withRow(pool,fn){
  const db=await pool.connect();
  try{
    await db.query('BEGIN');
    await db.query('INSERT INTO meridian_state(key,value) VALUES($1,$2::jsonb) ON CONFLICT(key) DO NOTHING',[KEY,'{}']);
    const {rows}=await db.query('SELECT value FROM meridian_state WHERE key=$1 FOR UPDATE',[KEY]);
    const d=rows[0].value;
    const result=await fn(d);
    await db.query('UPDATE meridian_state SET value=$2::jsonb,updated_at=now() WHERE key=$1',[KEY,json(d)]);
    await db.query('COMMIT');return result;
  }catch(error){try{await db.query('ROLLBACK')}catch{}throw error}
  finally{db.release()}
}
function status(d,c){
  return {configured:!!c,registered:validToken(d.token),verified:validToken(d.token)&&Number.isSafeInteger(d.verifiedAt),
    preferences:preferences(d.preferences),legacyEnabled:true};
}
function match(root,token){
  if(root.token===token)return root;
  if(root.pending?.token===token)return root.pending;
}
function deviceStatus(root,c,token,now){
  const device=match(root,token)??{},ch=device.challenge;
  const result={...status(device,c),activeElsewhere:root.token!==token&&status(root,c).verified};
  if(device===root&&result.verified)result.liquidationPct=limitFor(device);
  if(Number.isSafeInteger(ch?.expires)&&ch.expires>now&&ch.tries<5)result.testExpiresAt=ch.expires;
  if(Number.isSafeInteger(device.testRequestedAt)&&device.testRequestedAt+TEST_INTERVAL>now)
    result.retryAt=device.testRequestedAt+TEST_INTERVAL;
  if(deliveryErrors.has(device.deliveryError))result.deliveryError=device.deliveryError;
  return result;
}
function replace(root,device){
  for(const key of Object.keys(root))delete root[key];
  Object.assign(root,device);
}
export async function nativePushRoute(req,path,pool,readJsonBody,{env=process.env,now=Date.now,send=sendAPNS}={}){
  const c=config(env);
  if(!pool)return [503,{error:'native_store_unavailable'}];
  try{
    const action=path.slice(PREFIX.length);
    const legacy=req.method==='GET'&&path===PREFIX+'status';
    if(!legacy&&(req.method!=='POST'||!['status','register','threshold','preferences','test','confirm','unsubscribe'].includes(action)))return [404,{error:'native_route_unavailable'}];
    const b=legacy?null:await readJsonBody(req,8192);
    if(!legacy&&!validToken(b?.token))return [400,{error:'invalid_device'}];
    if(action==='status'){
      const {rows}=await pool.query('SELECT value FROM meridian_state WHERE key=$1',[KEY]);
      const root=rows[0]?.value??{};
      return [200,legacy?status(root,c):deviceStatus(root,c,b.token,now())];
    }
    return await withRow(pool,async root=>{
      const result=()=>[200,deviceStatus(root,c,b.token,now())];
      const d=match(root,b.token);
      if(action==='register'){
        if(!c)return [503,{error:'native_not_configured'}];
        if(!d){
          // A replacement may receive a test only. Keep the existing receiver
          // and its alarm deduplication state until the new code is confirmed.
          const fresh={token:b.token,preferences:preferences()};
          if(status(root,c).verified)root.pending=fresh;
          else replace(root,fresh);
        }
        return result();
      }
      if(!d)return [409,{error:'native_not_registered'}];
      if(action==='unsubscribe'){
        if(d===root)replace(root,root.pending??{});
        else delete root.pending;
        return result();
      }
      if(action==='threshold'){
        if(!c||d!==root||!status(d,c).verified)return [409,{error:'native_not_verified'}];
        if(!validLimit(b.liquidationPct))return [400,{error:'invalid_threshold'}];
        d.liquidationPct=b.liquidationPct;
        return result();
      }
      if(action==='preferences'){d.preferences=preferences(b.preferences);return result()}
      if(action==='test'){
        if(!c)return [503,{error:'native_not_configured'}];
        const at=now();
        if(at-(d.testRequestedAt??0)<TEST_INTERVAL)return [429,{error:'test_rate_limited'}];
        const code=String(randomInt(100000,1000000)),expires=at+TEST_TTL;
        d.testRequestedAt=at;
        // The confirmation code is available only in the notification, never in the API response.
        try{await send(c,d.token,{...event('test:'+at,'coverage','Meridian · Push-Test','Testcode: '+code+' · Bitte in der App bestätigen.'),expires})}
        catch(error){return [503,{error:failed(d,error)}]}
        delete d.deliveryError;
        d.challenge={hash:digest(code),expires,tries:0};
        return [202,{accepted:true,legacyEnabled:true}];
      }
      const ch=d.challenge;
      if(!ch||ch.expires<=now()||ch.tries>=5||!/^\d{6}$/.test(String(b.code??'')))return [400,{error:'invalid_or_expired_test'}];
      ch.tries++;
      if(!timingSafeEqual(Buffer.from(ch.hash,'hex'),Buffer.from(digest(String(b.code)),'hex')))return [400,{error:'confirmation_failed'}];
      d.verifiedAt=now();delete d.challenge;
      if(d!==root)replace(root,d);
      return result();
    });
  }catch(error){
    if(error?.code==='BODY_TOO_LARGE')return [413,{error:'request_body_too_large'}];
    if(error?.code==='INVALID_JSON')return [400,{error:'invalid_json'}];
    return [503,{error:'native_store_unavailable'}];
  }
}
export async function dispatchNativePush(pool,monitor,{env=process.env,now=Date.now,send=sendAPNS}={}){
  const c=config(env);
  if(!pool||!c)return {accepted:0};
  return withRow(pool,async d=>{
    if(!validToken(d.token)||!Number.isSafeInteger(d.verifiedAt))return {accepted:0};
    const plan=eventPlan(monitor,d,now());
    if(!plan)return {accepted:0};
    let accepted=0;
    for(const e of plan.pending){
      if(now()-plan.checked>MAX_AGE)break;
      try{
        await send(c,d.token,e);delete d.deliveryError;accepted++;plan.delivered.add(e.id);
        if(limitFor(d)>5&&e.id.startsWith('risk5:'))plan.delivered.add('risk'+limitFor(d)+':'+e.id.slice(6));
      }catch(error){
        failed(d,error);
        // Retain remaining events for the next fresh sample; never claim an APNs rejection delivered.
        break;
      }
    }
    d.delivered=[...plan.delivered];d.lastCheck=plan.checked;
    return {accepted};
  });
}
