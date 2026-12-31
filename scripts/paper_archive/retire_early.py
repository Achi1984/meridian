"""Retire Early only, within the runner writer lock. Never simulate an exit."""
import gzip
import os
from decimal import Decimal
import tempfile
from pathlib import Path
from archive import HASH, check, create, digest, encode, git, load, public, verify
from retire import persist, reread, remote
from runner_review import reconcile

BOT = 'top100-runner-early'
PAIR = (BOT + '.json', BOT + '-state.json')
BASE = Path('archive/paper-bots') / BOT
MARKER = BOT + '-retired.json'
STOP = BASE/'stopped.json'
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
          runner['sourceRevision'] == audit['sourceRevision'] == breadth['sourceRevision'],
          'mixed comparison window')
    # The other accounts may have advanced during an archive outage. Only after
    # both receipt checks, permit a fresh joint observation before reevaluating.
    if runner['sourceRevision'] != source:
        check(runner['asOf'] > report['asOf'], 'inconsistent comparison revision')
        return None
    # A new entry without a later executable quote must keep observing, never freeze.
    account = state['account']
    if (len(account['closed']) < 30 or
            any(not trade.get('lastExitQuote') for trade in account['positions'].values())):
        return None
    held, trades, metrics = reconcile(state['account'], report['portfolio'], breadth['breadthDecisions'])
    if len(trades) < 30 or metrics['realizedUSDT'] >= 0 or Decimal(metrics['netUSDT']) >= 0:
        return None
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


def confirm(folder, vault):
    """The isolated archive is authoritative. Never overwrite conflicting ledgers."""
    raw = (vault/STOP).read_bytes()
    receipt = load(raw)
    unchanged(folder, receipt)
    snapshot = vault/BASE/'final'/receipt['source']
    check(verify(snapshot, BOT) == (receipt['manifest'], []), 'cannot confirm archive')
    for name in PAIR:
        check(gzip.decompress((snapshot/(name+'.gz')).read_bytes()) == (folder/name).read_bytes(),
              'frozen data differs from archive')
    marker = folder/MARKER
    if marker.exists():
        check(marker.read_bytes() == raw, 'retirement receipts disagree')
    else:
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
            tmp.write(raw)
        Path(tmp.name).replace(marker)


def freeze(folder, vault):
    """Return True only when continuation is explicitly safe."""
    if (vault/STOP).exists():
        confirm(folder, vault)
        return False
    check(not (folder/MARKER).exists(), 'isolated receipt missing')
    head = git(folder, 'rev-parse', 'HEAD').decode().strip()
    rules = git('.', 'rev-parse', 'HEAD').decode().strip()
    prepared = prepare(folder, head, rules)
    if prepared is None:
        print('Early not eligible for retirement. Continue observing.')
        return True
    files, meta = prepared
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
    for name in (*PAIR, 'top100-runner-paper.json', 'top100-runner-audit.json', 'top100-runner-breadth.json'):
        check(git(folder,'rev-parse',latest+':'+name) == git(folder,'rev-parse',head+':'+name),
              'new comparison data')
    receipt = dict(bot=BOT, status='stopped', archive=commit, manifest=sha, source=head,
                   files={k:digest((folder/k).read_bytes()) for k in PAIR})
    unchanged(folder, receipt)
    (vault/STOP).write_bytes(encode(receipt))
    final = persist(vault, STOP, 'Record Early retirement after verified archival (#3236)')
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)/'copy'
        reread(copy, vault, final, BASE)
        check((copy/STOP).read_bytes() == encode(receipt), 'receipt readback failure')
        confirm(folder, copy)
    return False


if __name__ == '__main__':
    active = freeze(Path('published'), Path('early-vault'))
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            print('active=' + ('true' if active else 'false'), file=output)
