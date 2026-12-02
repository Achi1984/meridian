import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {replay} from '../scripts/emerging-spot-paper/engine.mjs';
import {replayRecordedFile} from '../scripts/emerging-spot-paper/recorded.mjs';

const args = process.argv.slice(2);
let result;
let input;
if (args.length === 0) {
  const inputPath = new URL('../scripts/emerging-spot-paper/fixture.json', import.meta.url);
  const inputBytes = await readFile(inputPath);
  input = {
    path: 'scripts/emerging-spot-paper/fixture.json',
    sha256: createHash('sha256').update(inputBytes).digest('hex')
  };
  result = replay(JSON.parse(inputBytes));
} else if (args.length === 2 && args[0] === '--recorded') {
  result = await replayRecordedFile(args[1]);
} else {
  throw new Error('Usage: node research/run-emerging-spot-holding-replay.mjs [--recorded <manifest.json>]');
}

if (result.source === 'synthetic-fixture') {
  const report = {
    schemaVersion: 'MERIDIAN-EMERGING-SPOT-HOLDING-REPLAY-1',
    source: result.source,
    input,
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
} else {
  console.log(JSON.stringify(result, null, 2));
}
