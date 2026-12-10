import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {hybridStatus} from '../v11/btc-hybrid-paper-status.js';

// Unmodified producer fixture at paper-dashboard-data commit 295ba600d57fd6197e67373833f151b170d20df9.
const fixture = JSON.parse(readFileSync(new URL('./fixtures/btc-hybrid-short-announcement.json',import.meta.url)));
const H = 3600000;
function published() {
  const r = structuredClone(fixture);
  r.publication = {announcementVersion:r.announcementVersion, remoteCommit:'e'.repeat(40), observedAt:r.announcedAt+1000};
  r.publicationStatus='verified_waiting_for_start';
  r.asOf=r.publication.observedAt;
  return r;
}
function paired(hours=1) {
  const r=published();
  const accounts = Object.fromEntries(['control','exception'].map(k=>[k,{totalNet:0,maxDrawdown:0,fundingVerified:true}]));
  r.hourly=Array.from({length:hours},(_,i)=>({hour:r.start+i*H,through:r.start+(i+1)*H,observedAt:r.start+(i+1)*H,accounts}));
  r.through=r.start+hours*H;
  Object.assign(r,{asOf:r.through,publicationStatus:'verified',phase:hours===672?'final':'forward',results:structuredClone(accounts)});
  return r;
}
test('real unpublished announcement and receipt without measured hours never expose PnL',()=>{
  let result=hybridStatus(fixture,fixture.asOf);
  assert.deepEqual(result.slice(1,3),['Angekündigt','Startnachweis ausständig']);
  const r=published();
  r.results=paired().results;
  result=hybridStatus(r,r.asOf);
  assert.equal(result[1],'Wartet auf erste Teststunde');
  assert.doesNotMatch(JSON.stringify(result),/USDT|Aktiv/);
  assert.equal(hybridStatus(r,r.asOf+3*H)[1],'Veraltet');
});
test('paired zero and separate results, drawdown and funding caveat',()=>{
  const r=paired();
  r.results.exception=r.hourly[0].accounts.exception={totalNet:-12.25,maxDrawdown:0.023,fundingVerified:false};
  const result=hybridStatus(r,r.asOf);
  assert.equal(result[1],'Aktiv');
  assert.match(result[4].join(' '),/Kontrolle: Netto 0 USDT.*Short-Ausnahme: Netto -12,25 USDT.*2,3 %.*geschätzt/);
  assert.equal(result[3],r.through);
});
test('missing, corrupt or inconsistent proof and account pairs fail closed',()=>{
  for (const change of [r=>delete r.results.control,r=>r.hourly[0].accounts.exception=null,
    r=>r.hourly[0].hour+=H,r=>r.publication.remoteCommit='',r=>r.publication.observedAt=r.start,
    r=>r.results.control.totalNet=null,r=>r.phase='final',r=>r.hourly[0].observedAt+=1]) {
    const r=paired();change(r);assert.equal(hybridStatus(r,r.asOf)[1],'Nicht verfügbar');
  }
  assert.equal(hybridStatus(null)[1],'Nicht verfügbar');
});
test('blocked with fresh asOf shows old paired through; missing hours and catchups separate',()=>{
  const r=paired(3);
  r.phase='blocked';r.asOf+=4*H;r.signals.missingDataHours=4;
  r.gaps=[{from:r.through,through:r.asOf,observedAt:r.asOf,unevaluatedHours:4}];
  r.catchups=[{from:r.start,through:r.through,observedAt:r.through,hours:3}];
  let result=hybridStatus(r,r.asOf);
  assert.equal(result[1],'Veraltet');assert.equal(result[3],r.through);assert.match(result[2],/Datenlücke/);
  assert.match(result[4].join(' '),/fehlend: 4 Std.*Lückenmeldungen: 1.*Nachgeholt: 3 Std/);
  r.asOf = r.through+H; r.gaps[0]={from:r.through,through:r.asOf,observedAt:r.asOf,unevaluatedHours:1};
  r.signals.missingDataHours=1;
  assert.equal(hybridStatus(r,r.asOf)[1],'Datenlücke');
});
test('final requires the entire paired interval and remains final as it ages',()=>{
  const r=paired(672);
  assert.equal(hybridStatus(r,r.asOf+200*H)[1],'Beendet');
  r.hourly.pop();assert.equal(hybridStatus(r,r.asOf)[1],'Nicht verfügbar');
});
