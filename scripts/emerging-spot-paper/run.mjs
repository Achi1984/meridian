import {readFile} from 'node:fs/promises';
import {closeSync, openSync, writeSync} from 'node:fs';
import {replay} from './engine.mjs';
import {replayRecordedFile} from './recorded.mjs';

const args = process.argv.slice(2);
if (!(args.length === 1 && args[0] !== '--recorded') &&
    !(args.length === 2 && args[0] === '--recorded') &&
    !(args.length === 4 && args[0] === '--recorded' && args[2] === '--details-jsonl')) {
  console.error('Usage: node scripts/emerging-spot-paper/run.mjs <synthetic-fixture.json> | --recorded <manifest.json> [--details-jsonl <new-file.jsonl>]');
  process.exitCode = 1;
} else {
  let detailFile = null;
  try {
    if (args[2] === '--details-jsonl') detailFile = openSync(args[3], 'wx');
    const writeDetail = detailFile === null ? undefined : (type, row) =>
      writeSync(detailFile, `${JSON.stringify({type, ...row})}\n`);
    const result = args[0] === '--recorded'
      ? await replayRecordedFile(args[1], {
        onCoverage: row => writeDetail?.('coverage', row),
        onExcludedEvent: row => writeDetail?.('excluded_event', row)
      })
      : replay(JSON.parse(await readFile(args[0], 'utf8')));
    console.log(JSON.stringify(result, null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  } finally {
    if (detailFile !== null) closeSync(detailFile);
  }
}
