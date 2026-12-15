import {execFileSync} from 'node:child_process';
import {pathToFileURL} from 'node:url';

const commitPattern = /^[0-9a-f]{40}$/;
function readAt(repo, commit, file) {
  if (!commitPattern.test(commit)) throw new Error('Full commit SHA required for ' + file);
  const bytes = execFileSync('git', ['--no-replace-objects', '-C', repo, 'show', commit + ':' + file],
    {maxBuffer: 8 * 1024 * 1024});
  return JSON.parse(bytes);
}

export function readArchive(repo, paperCommits) {
  if (!paperCommits.length) throw new Error('Provide chronological paper commit SHAs');
  const records = [];
  let previousSlot = -1;
  for (const paperCommit of paperCommits) {
    const paper = readAt(repo, paperCommit, 'emerging-spot-paper.json');
    const generation = paper.source?.generation;
    const discovery = readAt(repo, generation, 'spot-discovery.json');
    const slot = discovery.publicationSlotMs;
    const observed = Date.parse(discovery.observedAt);
    if (!Number.isSafeInteger(observed) || observed !== paper.source.observedAt ||
        !Number.isSafeInteger(paper.generatedAt) || paper.generatedAt < observed)
      throw new Error('Paper and discovery timestamps are inconsistent at ' + paperCommit);
    if (!Number.isSafeInteger(slot) || slot < 0 || slot % 300000 !== 0 || slot > observed || slot <= previousSlot)
      throw new Error('Invalid, repeated or out-of-order discovery slot at ' + paperCommit);
    if (!Array.isArray(discovery.signals) || discovery.signalCount !== discovery.signals.length ||
        !Number.isSafeInteger(paper.counts?.paperOpened) || paper.counts.paperOpened < 0)
      throw new Error('Invalid published counts at ' + paperCommit);
    previousSlot = slot;
    records.push({paperCommit, generation, slot, observedAt: discovery.observedAt,
      sourceStatus: paper.source.status, signals: discovery.signalCount,
      reportedPaperOpened: paper.counts.paperOpened, quoteStatus: paper.quoteFeed?.status ?? null});
  }
  return records;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [repo, ...commits] = process.argv.slice(2);
  console.log(JSON.stringify(readArchive(repo, commits), null, 2));
}
