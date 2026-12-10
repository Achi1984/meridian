import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {quartileStatus} from '../v11/paper-status.js';

const H=3600000;
const scheduled=JSON.parse(readFileSync(new URL('./fixtures/btc-entry-quartile-scheduled.json',import.meta.url)));
function measured(n=1) {
  const r=structuredClone(scheduled), account={equityUSDT:1000,realizedNetUSDT:0,openNetUSDT:0,
    openSide:0,closed:0,fundingVerified:true,unverifiedFundingHours:[]};
  const through=r.start+n*H;
  return Object.assign(r,{asOf:through+500,through,phase:n===672?'final':'observing',
    coveredHours:n,catchupHours:n-1,batches:[{first:r.start,through,observedAt:through+1000,catchupHours:n-1,
    receiptDigest:'1'.repeat(64)}],accounts:{original:structuredClone(account),quartile:structuredClone(account)},
    comparison:{original:{closed:0,open:0,totalNet:0},standalone:{closed:0,open:0,totalNet:0}}});
}
test('real scheduled report shows starting cash and no PnL until full coverage',()=>{
  let s=quartileStatus(scheduled,scheduled.asOf);
  assert.equal(s[1],'Wartet auf erste Teststunde');
  assert.match(s[2],/0\/672.*1.000 USDT/);
  assert.doesNotMatch(JSON.stringify(s),/Netto|offen|geschlossen/);
  s=quartileStatus({...scheduled,phase:'announced',proof:null},scheduled.asOf);
  assert.equal(s[1],'Angekündigt');
});
test('paired actual zeros accepted; separate realized and marked financing results',()=>{
  const r=measured(), now=r.through+2000;
  let s=quartileStatus(r,now);
  assert.equal(s[1],'Aktiv');assert.match(s[4].at(-1),/Netto 0 USDT.*0 offen.*0 geschlossen/);
  Object.assign(r.accounts.quartile,{equityUSDT:1005,realizedNetUSDT:7,openNetUSDT:-2,openSide:-1,closed:1,
    fundingVerified:false,unverifiedFundingHours:[r.start]});
  r.comparison.standalone={closed:1,open:1,totalNet:5};
  s=quartileStatus(r,now);
  assert.match(s[2],/Original 1.000 USDT · Quartil 1.005 USDT/);
  assert.match(s[4].at(-1),/realisiert 7, offen -2.*Short.*1 geschlossen.*geschätzt/);
});
test('gaps, stale throughput, catchup, and concluded coverage',()=>{
  const r=measured(2);
  r.phase='blocked';r.asOf=r.through+H;r.pendingHours=1;
  r.gaps=[{first:r.through,through:r.asOf,firstObservedAt:r.asOf,lastObservedAt:r.asOf}];
  let s=quartileStatus(r,r.asOf);assert.equal(s[1],'Datenlücke');assert.equal(s[3],r.through);
  s=quartileStatus(r,r.asOf+3*H);assert.equal(s[1],'Veraltet');assert.match(s[4].join(' '),/Nachgeholt: 1/);
  const final=measured(672);assert.equal(quartileStatus(final,final.end+10*H)[1],'Beendet');
});
test('rejects unpaired results, wrong side, inconsistent cash, unproven/partial batch and premature final',()=>{
  for(const corrupt of [r=>delete r.accounts.original,r=>r.accounts.original.equityUSDT=0,
    r=>r.comparison.standalone.totalNet=null,r=>r.batches[0].first+=H,r=>r.batches[0].receiptDigest='',
    r=>r.catchupHours++,r=>r.proof.observedAt=r.start,r=>r.accounts.quartile.openSide='0',r=>r.phase='final']){
    const r=measured();corrupt(r);assert.equal(quartileStatus(r,r.through+H)[1],'Nicht verfügbar');
  }
  assert.equal(quartileStatus(null)[1],'Nicht verfügbar');
});
