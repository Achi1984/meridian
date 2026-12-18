import {test} from 'node:test';
import assert from 'node:assert/strict';
import {v4StageBStatus, cubrikDemoStatus} from '../v11/paper-status.js';

const NOW = Date.UTC(2026, 11, 14, 22);
const base = {id:'PERSISTENT-CROSS-VENUE-FUNDING-SPREAD-V4-STAGE-B', mode:'paper', orders:0, generatedAt:'2026-12-14T20:27:47.878Z'};

test('V4 stage B waiting, interim, final and invalid', () => {
  const w = v4StageBStatus({...base, status:'WAITING'}, NOW);
  assert.deepEqual(w.slice(0,2), ['warn','Wartet']);
  const sum = {net:120.5, stressNet:40, funding:200, costs:80, fundingToCost:2.5, roundTrips:3};
  const at = Date.UTC(2027,2,9);
  const i = v4StageBStatus({...base, generatedAt:new Date(at).toISOString(), status:'INTERIM', decisionMonths:['2027-01','2027-02'], summary:sum}, at+1000);
  assert.equal(i[0],'on'); assert.match(i[2],/Netto \+121 USD/); assert.match(i[2],/Funding\/Kosten 2,5/); assert.equal(i[4].length,3);
  const f = v4StageBStatus({...base, generatedAt:new Date(at).toISOString(), status:'FINAL', decision:'V4_STAGE_B_FAIL', decisionMonths:['2027-01'], summary:sum}, at);
  assert.deepEqual(f.slice(0,2), ['off','Nicht bestanden']);
  assert.equal(v4StageBStatus({...base, orders:1, status:'WAITING'}, NOW)[0], 'unknown');
  assert.equal(v4StageBStatus({...base, status:'WAITING'}, NOW + 60*86400000)[1], 'Stand veraltet');
});

test('cubrik demo ledger', () => {
  const r = {id:'MERIDIAN-AURUM-CUBRIK-DEMO', account:'demo', asOf:NOW-3600000, agents:[
    {key:'aurum', name:'Aurum 0,6 %', trades:0, realizedUsd:0, openUsd:0},
    {key:'full', name:'Full Risk 10 %', trades:1, realizedUsd:1889.48, openUsd:4546.2, status:'Short offen'}]};
  const s = cubrikDemoStatus(r, NOW);
  assert.equal(s[0],'on'); assert.match(s[2],/^1 aktiv: Full Risk 10 % · Summe \+6.436 USD$/);
  assert.match(cubrikDemoStatus({...r, agents:[r.agents[0]]}, NOW)[2], /^Keine aktiven Agents · 1 im Ledger$/);
  assert.match(cubrikDemoStatus({...r, agents:[...r.agents, {key:'p', name:'M5', trades:0, realizedUsd:0, openUsd:0, status:'pausiert 15.12.'}]}, NOW)[2], /^1 aktiv: Full Risk 10 %/);
  assert.match(s[4][0],/^Alle Agents gesamt \+6.436 USD · ohne Full Risk 0 USD \(Full Risk: 1 Trade\)$/);
  assert.match(s[4][2],/Summe \+6.436 USD/);
  assert.equal(cubrikDemoStatus({...r, account:'live'}, NOW)[0],'unknown');
  assert.equal(cubrikDemoStatus(r, NOW + 8*86400000)[1],'Stand veraltet');
});
