import {readFile} from 'node:fs/promises';
import {replay} from './engine.mjs';

if (process.argv.length !== 3) {
  console.error('Usage: node scripts/emerging-spot-paper/run.mjs <synthetic-fixture.json>');
  process.exitCode = 1;
} else {
  try {
    const input = JSON.parse(await readFile(process.argv[2], 'utf8'));
    console.log(JSON.stringify(replay(input), null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
