import {createHash} from 'node:crypto';
import {writeFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {withMobileChrome} from '../../test/helpers/v11-cdp.mjs';

const dashboard='https://achi1984.github.io/meridian/v11/#btc-entry-quartile';
const api='https://api.github.com/repos/Achi1984/meridian';
const file='btc-entry-quartile-forward.json';
const branch='paper-dashboard-data';
const source=api+'/contents/'+file+'?ref='+branch;
const hour=3600000;
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));

class AuditError extends Error {
  constructor(status,reason){super(reason);this.status=status;}
}
function requireEvidence(ok,reason){if(!ok)throw new AuditError('missing_evidence',reason);}

async function github(path,accept,token){
  const headers={Accept:accept};
  if(token)headers.Authorization='Bearer '+token;
  const response=await fetch(api+path,{headers,signal:AbortSignal.timeout(20000),redirect:'error'});
  requireEvidence(response.ok,'GitHub journal request returned HTTP '+response.status);
  return response;
}
async function latestCommit(token,cutoff){
  const query=new URLSearchParams({sha:branch,path:file,per_page:'1'});
  if(cutoff)query.set('until',cutoff);
  const commits=await (await github('/commits?'+query,'application/vnd.github+json',token)).json();
  requireEvidence(/^[\da-f]{40}$/.test(commits[0]?.sha),'No publication found for this time');
  return commits[0].sha;
}

export function validateJournal(r){
  requireEvidence(r.version==='btc-entry-quartile-forward-v1' && r.rules?.instrument==='BTC-USDT-SWAP' &&
    r.rules.hours===672 && r.rules.startCashUSDT===1000 && r.proof?.announcementDigest===r.announcementDigest &&
    /^[a-f0-9]{64}$/.test(r.announcementDigest) && /^[a-f0-9]{40}$/.test(r.proof?.commit) &&
    Number.isSafeInteger(r.start) && Number.isSafeInteger(r.through) && Number.isSafeInteger(r.asOf) &&
    Number.isSafeInteger(r.coveredHours) && r.coveredHours>0 && r.coveredHours<=672 &&
    r.start+r.coveredHours*hour===r.through && r.asOf>=r.through && r.proof.observedAt<r.start &&
    r.proof.observedAt>=r.announcedAt && ['observing','blocked','final'].includes(r.phase),
    'No valid completed paired publication');
  let through=r.start,caught=0;
  requireEvidence(Array.isArray(r.batches) && Array.isArray(r.gaps),'Missing batches or gap journal');
  for(const batch of r.batches){
    requireEvidence(batch.first===through && batch.through>through && (batch.through-through)%hour===0 &&
      batch.observedAt>=batch.through && /^[a-f0-9]{64}$/.test(batch.receiptDigest) &&
      Number.isSafeInteger(batch.catchupHours) && batch.catchupHours>=0,'Incomplete batch receipt');
    through=batch.through;caught+=batch.catchupHours;
  }
  requireEvidence(through===r.through && caught===r.catchupHours && Number.isSafeInteger(r.pendingHours) &&
    r.pendingHours>=0 && ((r.phase==='blocked')===(r.pendingHours>0)),'Invalid coverage totals');
  for(const [name,group] of [['original','original'],['quartile','standalone']]){
    const a=r.accounts?.[name], g=r.comparison?.[group];
    requireEvidence(r.initialCashUSDT?.[name]===1000 && a && g &&
      [a.realizedNetUSDT,a.openNetUSDT,a.equityUSDT,g.totalNet].every(Number.isFinite) &&
      Math.abs(1000+a.realizedNetUSDT+a.openNetUSDT-a.equityUSDT)<1e-7 &&
      Math.abs(1000+g.totalNet-a.equityUSDT)<1e-7 && Number.isSafeInteger(a.closed) && a.closed>=0 &&
      [-1,0,1].includes(a.openSide) && g.closed===a.closed && g.open===Math.abs(a.openSide) &&
      typeof a.fundingVerified==='boolean' && Array.isArray(a.unverifiedFundingHours) &&
      a.fundingVerified===(a.unverifiedFundingHours.length===0), 'Incomplete account evidence: '+name);
  }
}

// Use the browser's locale conventions, independently of the deployed app's formatter and data loader.
export function expectedRow(r,now){
  const number=new Intl.NumberFormat('de-AT',{maximumFractionDigits:2});
  const fmt=n=>number.format(n);
  const time=new Intl.DateTimeFormat('de-AT',{dateStyle:'short',timeStyle:'short',timeZone:'Europe/Vienna'});
  const stamp=new Intl.DateTimeFormat('de-AT',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Vienna'});
  const progress=r.coveredHours+'/672 gemeinsame Stunden';
  const lines=[], totals=[];
  for(const [key,name] of [['original','Original'],['quartile','Quartil']]){
    const a=r.accounts[key];
    const side={0:'0 offen',1:'1 offen (Long)','-1':'1 offen (Short)'}[a.openSide];
    totals.push(name+' '+fmt(a.equityUSDT)+' USDT');
    lines.push(name+': Kontowert '+fmt(a.equityUSDT)+' USDT · Netto '+fmt(r.comparison[key==='original'?'original':'standalone'].totalNet)+
      ' USDT (realisiert '+fmt(a.realizedNetUSDT)+', offen '+fmt(a.openNetUSDT)+') · '+side+' · '+a.closed+' geschlossen'+
      (a.fundingVerified?'':' · Funding unvollständig, Werte geschätzt'));
  }
  const stale=now-Math.min(r.asOf,r.through)>7200000;
  return {status:r.phase==='final'?'Beendet':stale?'Veraltet':r.phase==='blocked'?'Datenlücke':'Aktiv',
    summary:[...totals,progress,...(r.phase==='blocked'?['Datenlücke']:[]),'Stand',stamp.format(r.through)+' Wien'].join(' · '),
    through:'Ausgewertet bis '+time.format(r.through)+' Wien',
    coverage:'Ausstehend wegen Datenlücke: '+r.pendingHours+' Std. · Nachgeholt: '+r.catchupHours+' Std. · Lückenmeldungen: '+r.gaps.length,
    accounts:lines};
}
export function differences(expected,visible){
  const norm=s=>(s??'').replace(/\s+/gu,' ').trim();
  const lines=visible.lines.map(norm);
  return [
    ...['status','summary'].filter(k=>norm(visible[k])!==norm(expected[k])),
    ...['through','coverage'].filter(k=>!lines.includes(norm(expected[k]))),
    ...expected.accounts.filter(want=>!lines.includes(norm(want))).map(s=>s.split(':')[0])
  ];
}

// Only read the requested visible row. No tokens, page dumps or private dashboard data in evidence.
export function readScreen(){
  const shown=el=>el && el.checkVisibility() && el.getClientRects().length>0;
  if(shown(document.querySelector('#app-access-gate')))return {gate:true};
  const row=document.querySelector('#btc-entry-quartile');
  if(!shown(row))return null;
  const lines=[...row.querySelectorAll('details p')].filter(shown)
    .map(p=>p.innerText.split(' · Letzte Stunde:')[0]);
  return {status:row.querySelector('span')?.innerText,summary:row.querySelector('small')?.innerText,lines};
}
async function evaluate(call,expression){
  const res=await call('Runtime.evaluate',{expression,returnByValue:true});
  if(res.exceptionDetails)throw new AuditError('browser_error','Browser probe failed');
  return res.result.value;
}
async function liveEvidence(report,password){
  let received;
  return withMobileChrome(process.env.CHROME_PATH,390,dashboard,async call=>{
    let submitted=false;
    for(let i=0;i<120;i++){
      const view=await evaluate(call,'('+readScreen+')()');
      if(view?.gate){
        if(!password)throw new AuditError('access_blocked','MERIDIAN_DASHBOARD_READ_PASSWORD is missing');
        if(!submitted){
          const ok=await evaluate(call,`(()=>{
            if(location.href!==${JSON.stringify(dashboard)})return false;
            const form=document.querySelector('#app-access-form');
            const input=form?.querySelector('#app-access-password');
            if(!input || input.type!=='password')return false;
            input.value=${JSON.stringify(password)};
            form.requestSubmit();return true;
          })()`);
          if(!ok)throw new AuditError('access_blocked','Expected deployed access form is unavailable');
          submitted=true;
        }
      } else if(view){
        requireEvidence(received?.status===200,'The live page did not receive a successful journal response');
        const body=await call('Network.getResponseBody',{requestId:received.requestId});
        const bytes=Buffer.from(body.body,body.base64Encoded?'base64':'utf8');
        const {accounts,asOf,through,phase,coveredHours,pendingHours,catchupHours,gaps,comparison}=report;
        const expect=await evaluate(call,'('+expectedRow+')('+JSON.stringify({
          accounts,asOf,through,phase,coveredHours,pendingHours,catchupHours,gaps,comparison})+',Date.now())');
        return {visible:view,expected:expect,servedDigest:digest(bytes)};
      }
      await wait(250);
    }
    const last=await evaluate(call,'('+readScreen+')()');
    throw new AuditError(last?.gate?'access_blocked':'missing_evidence',
      last?.gate?'Dashboard remained locked after normal submission':'Deployed comparison row did not appear');
  },844,async call=>{
    call.onEvent('Network.responseReceived',({requestId,response})=>{
      if(response.url===source)received={requestId,status:response.status};
    });
    await call('Network.enable');
  });
}
export function classify(evidence,sameBody,sameCommit){
  if(!sameBody)return {status:sameCommit?'mismatch':'snapshot_race',
    reason:sameCommit?'Displayed source bytes differ from immutable journal':'Another journal was published before the live read'};
  const fields=differences(evidence.expected,evidence.visible);
  return fields.length?{status:'mismatch',fields}:{status:'pass'};
}
export async function audit({token,password,cutoff}){
  const result={dashboard,checkedAt:new Date().toISOString()};
  try{
    const sha=await latestCommit(token,cutoff);
    result.commit=sha;
    result.journal='https://github.com/Achi1984/meridian/blob/'+sha+'/'+file;
    const bytes=Buffer.from(await (await github('/contents/'+file+'?ref='+sha,'application/vnd.github.raw+json',token)).arrayBuffer());
    result.journalDigest=digest(bytes);
    const report=JSON.parse(bytes.toString('utf8'));
    validateJournal(report);
    result.through=new Date(report.through).toISOString();
    const evidence=await liveEvidence(report,password);
    result.visible=evidence.visible;
    result.servedDigest=evidence.servedDigest;
    const sameBody=result.journalDigest===evidence.servedDigest;
    const sameCommit=sameBody || await latestCommit(token)===sha;
    Object.assign(result,classify(evidence,sameBody,sameCommit));
  }catch(error){
    result.status=error.status??'audit_error';
    result.reason=error instanceof AuditError?error.message:'Could not finish the read-only audit';
  }
  return result;
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
  const token=process.env.GITHUB_TOKEN,password=process.env.MERIDIAN_DASHBOARD_READ_PASSWORD;
  delete process.env.MERIDIAN_DASHBOARD_READ_PASSWORD;
  delete process.env.GITHUB_TOKEN;
  const result=await audit({token,password,cutoff:process.env.PUBLICATION_CUTOFF || undefined});
  const evidence=JSON.stringify(result,null,2);
  await writeFile('btc-dashboard-audit.json',evidence+'\n');
  console.log(evidence);
  if(result.status!=='pass')process.exitCode=1;
}
