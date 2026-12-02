import {readFile} from 'node:fs/promises';
import {replay} from './engine.mjs';
import {replayRecordedFile} from './recorded.mjs';

const args = process.argv.slice(2);
if (!(args.length === 1 && args[0] !== '--recorded') &&
    !(args.length === 2 && args[0] === '--recorded')) {
  console.error('Usage: node scripts/emerging-spot-paper/run.mjs <synthetic-fixture.json> | --recorded <manifest.json>');
  process.exitCode = 1;
} else {
  try {
    const result = args[0] === '--recorded'
      ? await replayRecordedFile(args[1])
      : replay(JSON.parse(await readFile(args[0], 'utf8')));
    console.log(JSON.stringify(result, null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
