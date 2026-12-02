import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {replay} from '../scripts/emerging-spot-paper/engine.mjs';

const inputPath = new URL('../scripts/emerging-spot-paper/fixture.json', import.meta.url);
const inputBytes = await readFile(inputPath);
const result = replay(JSON.parse(inputBytes));
const report = {
  schemaVersion: 'MERIDIAN-EMERGING-SPOT-HOLDING-REPLAY-1',
  source: result.source,
  input: {
    path: 'scripts/emerging-spot-paper/fixture.json',
    sha256: createHash('sha256').update(inputBytes).digest('hex')
  },
  asOf: result.asOf,
  costAssumptions: result.costAssumptions,
  historicalEvidence: result.historicalEvidence,
  arms: Object.fromEntries(Object.entries(result.arms).map(([policy, arm]) => [policy, {
    pairedEntryCount: result.entries.length,
    maturePairedCount: arm.maturePairedCount,
    realizedNetProceeds: arm.realizedNetProceeds,
    realizedNetReturn: arm.realizedNetReturn,
    openPositions: arm.openPositions,
    unpricedCases: arm.unpricedCases
  }])),
  excludedEvents: result.excludedEvents
};

console.log(JSON.stringify(report, null, 2));
