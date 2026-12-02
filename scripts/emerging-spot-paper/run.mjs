import {readFile} from 'node:fs/promises';
import {closeSync, linkSync, mkdtempSync, openSync, rmSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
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
  let workDir;
  let stagedPath;
  try {
    if (args[2] === '--details-jsonl') {
      workDir = mkdtempSync(join(dirname(args[3]), '.replay-'));
      stagedPath = join(workDir, 'details.jsonl');
      detailFile = openSync(stagedPath, 'wx');
    }
    const writeDetail = detailFile === null ? undefined : (type, row) =>
      writeFileSync(detailFile, `${JSON.stringify({type, ...row})}\n`);
    const result = args[0] === '--recorded'
      ? await replayRecordedFile(args[1], {
        onCoverage: row => writeDetail?.('coverage', row),
        onExcludedEvent: row => writeDetail?.('excluded_event', row)
      })
      : replay(JSON.parse(await readFile(args[0], 'utf8')));
    const summary = JSON.stringify(result, null, 2);
    if (detailFile !== null) {
      closeSync(detailFile);
      detailFile = null;
      linkSync(stagedPath, args[3]);
    }
    console.log(summary);
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  } finally {
    if (detailFile !== null) closeSync(detailFile);
    if (workDir) rmSync(workDir, {recursive: true, force: true});
  }
}
