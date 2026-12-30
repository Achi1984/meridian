import test from 'node:test';
import assert from 'node:assert/strict';
import { auditTrials } from '../scripts/research/trial-register.mjs';

const register = (...attempts) => ({
  schemaVersion: 'MERIDIAN_TRIAL_REGISTER_V1', historicalLedger: 'STRATEGY-TRIAL-LEDGER-20261015', attempts
});
const trial = (n, changes = {}) => ({
  attemptId: 'fixture-' + n, strategyIdentity: 'fixture', family: 'fixture', variant: 'A',
  codeCommit: 'a'.repeat(40), stage: 'HOLDOUT', status: 'FAIL', evidence: 'synthetic fixture',
  startUTC: '2000-01-01T00:00:00Z', endUTC: '2000-02-01T00:00:00Z',
  runIdentity: { provider: 'fixture', runId: 'run-' + n, runAttempt: 1 }, ...changes
});

test('limited historical inventory never certifies coverage, independence or capacity', () => {
  const x = auditTrials(register());
  assert.equal(x.historical.counts.attemptRecords, 20);
  assert.equal(x.historical.counts.resultRecords, 12);
  assert.equal(x.historical.byStatus.FAILED, 2);
  assert.equal(x.historical.byStatus.TECHNICAL_INVALID, 1);
  assert.equal(x.historical.status, 'BOUNDED_INVENTORY_INCOMPLETE');
  assert.equal(x.remainingBudget, 'UNKNOWN');
  assert.equal(x.exactTotalAttempts, 'UNKNOWN');
  assert.equal(x.completenessCertified || x.independentHoldoutCertified || x.executionAuthorized, false);
});
test('retains failed, successful and technical attempts and identifies repeated designs', () => {
  const statuses = ['PASS','FAIL','TECHNICAL_INVALID','CANCELLED','ABORTED'];
  const x = auditTrials(register(...statuses.map((status, i) => trial(i,{status, stage:'SYNTHETIC'}))));
  assert.equal(x.additions.records, statuses.length);
  for (const status of statuses) assert.equal(x.additions.byStatus[status], 1);
  assert.equal(x.additions.repeatedDesigns.length, 4);
  assert.equal(x.additions.holdoutOverlaps.length, 0);
});
test('detects partial reuse after failure, across variants and development', () => {
  for (const stage of ['HOLDOUT','DEVELOPMENT']) {
    const a = trial(1,{stage});
    const b = trial(2,{strategyIdentity:'other', family:'other', variant:'B', status:'PASS',
      startUTC:'2000-01-31T23:59:59Z', endUTC:'2000-03-01T00:00:00Z'});
    for (const order of [[a,b],[b,a]]) {
      const x = auditTrials(register(...order));
      assert.deepEqual(x.additions.holdoutOverlaps,[{attemptId:order[1].attemptId, overlaps:order[0].attemptId}]);
      assert.equal(x.additions.records, 2);
    }
  }
});
test('adjacent UTC windows and synthetic examples do not overlap a holdout', () => {
  const x = auditTrials(register(trial(1),trial(2,{stage:'SYNTHETIC'}),
    trial(3,{startUTC:'2000-02-01T00:00:00Z',endUTC:'2000-03-01T00:00:00Z'})));
  assert.equal(x.additions.holdoutOverlaps.length, 0);
});
test('rejects duplicate IDs, duplicate runs and ambiguous legacy reruns', () => {
  for (const changes of [{attemptId:'fixture-1'},{runIdentity:trial(1).runIdentity},
    {attemptId:'attempt-lowvol-v1-discovery'},
    {runIdentity:{provider:'github_actions',runId:'37129972221',runAttempt:2}}]) {
    assert.throws(() => auditTrials(register(trial(1),trial(2,changes))), /Duplicate/);
  }
});
test('does not silently overwrite failures or reorder earlier records', () => {
  const a = trial(1), b = trial(2);
  assert.equal(auditTrials(register(a,b),register(a)).prefixChecked, true);
  for (const rows of [[b,a],[a],[{...a,status:'PASS'},b]]) {
    assert.throws(() => auditTrials(register(...rows),register(a,b)), /Earlier entries/);
  }
});
test('rejects missing evidence, unsupported flags, invalid dates and attempt numbers', () => {
  for (const x of [{evidence:' '},{executionAuthorized:true},{codeCommit:'main'},{status:'OK'},
    {startUTC:'2000-02-01T00:00:00Z'},{endUTC:'2000-02-30T00:00:00Z'},
    {runIdentity:{...trial(1).runIdentity, runAttempt:0}}]) {
    assert.throws(() => auditTrials(register(trial(1,x))));
  }
});

import {readFileSync} from 'node:fs';
test('committed register has no unresolved holdout overlaps',()=>{
  const ledger = JSON.parse(readFileSync(new URL('../docs/strategy-lab/trial-register.json',import.meta.url),'utf8'));
  assert.deepEqual(auditTrials(ledger).additions.holdoutOverlaps,[]);
});
