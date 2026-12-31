"""Retire Early only, within the runner writer lock. Never simulate an exit."""
import gzip
import tempfile
from pathlib import Path
from archive import HASH, check, create, digest, encode, git, load, public, verify
from retire import persist, reread, remote
from runner_review import reconcile

BOT = 'top100-runner-early'
PAIR = (BOT + '.json', BOT + '-state.json')
BASE = Path('archive/paper-bots') / BOT
MARKER = BOT + '-retired.json'
DASH = 'paper-dashboard-data'


def prepare(folder, head, rules):
    names = (*PAIR, 'top100-runner-paper.json', 'top100-runner-audit.json',
             'top100-runner-breadth.json')
    raw = {name: (folder/name).read_bytes() for name in names}
    for data in raw.values():
        public(data)
    report, state, runner, audit, breadth = [load(raw[name]) for name in names]
    source = report['latestScan']['sourceRevision']
    check(all(HASH.fullmatch(s) for s in (source, head, rules)), 'unbound source')
    check(report['protocol'] == 'top100-acceleration-v1' and
          report['asOf'] == state['account']['asOf'] and
          runner['sourceRevision'] == audit['sourceRevision'] == breadth['sourceRevision'] == source,
          'mixed comparison window')
    held, trades, metrics = reconcile(state['account'], report['portfolio'], breadth['breadthDecisions'])
    check(len(trades) >= 30 and metrics['realizedUSDT'] < 0 and float(metrics['netUSDT']) < 0,
          'Early no longer eligible')
    files = {f'{name}.gz': gzip.compress(data, mtime=0) for name, data in raw.items()}
    files.update({'positions.json': encode(held), 'trades.json': encode(trades),
                  'metrics.json': encode(metrics)})
    meta = dict(schema=1, bot=BOT, status='final_observations', openPositions=len(held),
                commits={DASH:head, 'spot-discovery':source, 'main':rules}, gaps=[])
    return files, meta


def unchanged(folder, receipt):
    check(receipt['bot'] == BOT and receipt['status'] == 'stopped' and
          HASH.fullmatch(receipt['archive']) and HASH.fullmatch(receipt['source']),
          'unknown retirement')
    for name in PAIR:
        check(receipt['files'][name] == digest((folder/name).read_bytes()), 'frozen data changed')


def freeze(folder, vault):
    if (folder/MARKER).exists():
        receipt = load((folder/MARKER).read_bytes())
        unchanged(folder, receipt)
        check(verify(vault/BASE/'final'/receipt['source'], BOT) == (receipt['manifest'], []),
              'cannot confirm archive')
        return
    head = git(folder, 'rev-parse', 'HEAD').decode().strip()
    rules = git('.', 'rev-parse', 'HEAD').decode().strip()
    files, meta = prepare(folder, head, rules)
    path = BASE/'final'/head
    sha, gaps = create(vault/path, BOT, files, meta)
    check(not gaps, 'incomplete archive')
    if git(vault, 'status', '--porcelain', '--', str(path)):
        commit = persist(vault, path, 'Verify final Early comparison before retirement (#3236)')
    else:
        commit = git(vault, 'rev-parse', 'HEAD').decode().strip()
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)/'copy'
        reread(copy, vault, commit, path)
        check(verify(copy/path, BOT) == (sha, []), 'readback mismatch')
        for name in PAIR:
            check(gzip.decompress((copy/path/(name+'.gz')).read_bytes()) == (folder/name).read_bytes(),
                  'ledger mismatch')
    latest = remote(folder, 'refs/heads/'+DASH)
    for name in (*PAIR, 'top100-runner-paper.json', 'top100-runner-breadth.json'):
        check(git(folder,'rev-parse',latest+':'+name) == git(folder,'rev-parse',head+':'+name),
              'new comparison data')
    receipt = dict(bot=BOT, status='stopped', archive=commit, manifest=sha, source=head,
                   files={k:digest((folder/k).read_bytes()) for k in PAIR})
    unchanged(folder, receipt)
    (folder/MARKER).write_bytes(encode(receipt))


if __name__ == '__main__':
    freeze(Path('published'), Path('early-vault'))
