// Inventory only. No evaluator, market data, result imports or release authority.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { validateTrialLedger } from '../../docs/strategy-lab/validate-trial-ledger.mjs';

const docs = new URL('../../docs/strategy-lab/', import.meta.url);
const history = readFileSync(new URL('historical-trial-ledger-20261015.json', docs), 'utf8');
if (createHash('sha256').update(history.replaceAll('\r\n', '\n')).digest('hex') !==
    'da14af599f6b201df935603eea200d5c1a04d0beff8fb3609a81de5611ad58cf') {
  throw Error('Historical ledger changed. Review the inventory before updating the pin.');
}
const source = JSON.parse(history);
const checked = validateTrialLedger(source);
if (!checked.valid || checked.inputCoverageClaim !== 'INCOMPLETE' || source.executionAuthorized !== false ||
    checked.remainingBudget !== 'UNKNOWN') throw Error('Invalid historical inventory');

function requireValue(ok, message) {
  if (!ok) throw TypeError(message);
}
function fields(value, expected, label) {
  requireValue(value && typeof value === 'object' && !Array.isArray(value) &&
    isDeepStrictEqual(Object.keys(value).sort(), expected.split(' ').sort()), 'Invalid fields: ' + label);
}
function utc(value) {
  return typeof value === 'string' && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(value) &&
    Number.isFinite(Date.parse(value)) && new Date(value).toISOString() === value.replace('Z', '.000Z');
}
function id(value) {
  return typeof value === 'string' && /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$/.test(value);
}
function countBy(rows, key) {
  const counts = Object.create(null);
  for (const row of rows) counts[row[key]] = (counts[row[key]] ?? 0) + 1;
  return counts;
}
function validate(register) {
  fields(register, 'schemaVersion historicalLedger attempts', 'register');
  requireValue(register.schemaVersion === 'MERIDIAN_TRIAL_REGISTER_V1' &&
    register.historicalLedger === source.opId && Array.isArray(register.attempts) &&
    register.attempts.length <= 4096, 'Invalid register header or size');
  const ids = new Set(source.attempts.map(a => a.attemptId));
  // All legacy run attempts are unknown. A new attempt number cannot disambiguate them.
  const legacy = new Set(source.attempts.map(a => JSON.stringify([a.runIdentity.provider, a.runIdentity.runId])));
  const runs = new Set();
  for (const [index, trial] of register.attempts.entries()) {
    fields(trial, 'attemptId strategyIdentity variant family codeCommit stage startUTC endUTC status runIdentity evidence', 'attempt ' + index);
    for (const name of ['attemptId', 'strategyIdentity', 'variant', 'family']) {
      requireValue(id(trial[name]), 'Invalid ' + name + ' at ' + index);
    }
    const key = trial.attemptId;
    requireValue(!ids.has(key), 'Duplicate attemptId: ' + key);
    ids.add(key);
    requireValue(typeof trial.codeCommit === 'string' && /^[0-9a-f]{40}$/.test(trial.codeCommit) &&
      typeof trial.evidence === 'string' && trial.evidence.trim().length > 0 && trial.evidence.length <= 512,
      'Missing code or evidence: ' + key);
    requireValue(['SYNTHETIC', 'DEVELOPMENT', 'HOLDOUT'].includes(trial.stage) &&
      ['PASS', 'FAIL', 'TECHNICAL_INVALID', 'CANCELLED', 'ABORTED'].includes(trial.status),
      'Invalid stage or status: ' + key);
    requireValue(utc(trial.startUTC) && utc(trial.endUTC) && trial.startUTC < trial.endUTC,
      'Invalid UTC window: ' + key);
    fields(trial.runIdentity, 'provider runId runAttempt', key);
    const { provider, runId, runAttempt } = trial.runIdentity;
    requireValue(id(provider) && /^[a-z][a-z0-9_-]*$/.test(provider) && id(runId) &&
      (provider !== 'github_actions' || /^[1-9]\d*$/.test(runId)) &&
      Number.isSafeInteger(runAttempt) && runAttempt > 0, 'Invalid run: ' + key);
    const run = JSON.stringify([provider, runId, runAttempt]);
    requireValue(!legacy.has(JSON.stringify([provider, runId])) && !runs.has(run), 'Duplicate or unresolved run: ' + key);
    runs.add(run);
  }
  return register.attempts;
}

export function auditTrials(register, previous) {
  const rows = validate(register);
  if (previous !== undefined) {
    const prior = validate(previous);
    requireValue(isDeepStrictEqual(rows.slice(0, prior.length), prior), 'Earlier entries deleted, reordered or modified');
  }
  const replays = [], repeats = [], designs = new Map();
  for (const [index, row] of rows.entries()) {
    const design = JSON.stringify([row.strategyIdentity, row.variant, row.stage, row.startUTC, row.endUTC]);
    if (designs.has(design)) repeats.push({ attemptId: row.attemptId, first: designs.get(design) });
    else designs.set(design, row.attemptId);
    if (row.stage === 'SYNTHETIC') continue;
    // Conservatively flag overlap even after renaming, a failed trial or a code change.
    // Keep at most one witness per row. Never discard an inconvenient result.
    for (let i = 0; i < index; i++) {
      const earlier = rows[i];
      if (earlier.stage === 'SYNTHETIC' || (row.stage !== 'HOLDOUT' && earlier.stage !== 'HOLDOUT')) continue;
      if (earlier.startUTC < row.endUTC && row.startUTC < earlier.endUTC) {
        replays.push({ attemptId: row.attemptId, overlaps: earlier.attemptId });
        break;
      }
    }
  }
  return {
    historical: { status: source.status, counts: checked.counts, byStatus: countBy(source.attempts, 'status'),
      windowsReconciled: false },
    additions: { records: rows.length, byStatus: countBy(rows, 'status'), byStage: countBy(rows, 'stage'),
      byFamily: countBy(rows, 'family'), repeatedDesigns: repeats, holdoutOverlaps: replays },
    prefixChecked: previous !== undefined, completenessCertified: false, independentHoldoutCertified: false,
    exactTotalAttempts: 'UNKNOWN', remainingBudget: 'UNKNOWN', executionAuthorized: false
  };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    requireValue(process.argv.length <= 3, 'Usage: node scripts/research/trial-register.mjs [previous-register.json]');
    const read = path => JSON.parse(readFileSync(path, 'utf8'));
    const audit = auditTrials(read(new URL('trial-register.json', docs)), process.argv[2] ? read(process.argv[2]) : undefined);
    console.log(JSON.stringify(audit, null, 2));
    if (audit.additions.holdoutOverlaps.length) process.exitCode = 2;
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
