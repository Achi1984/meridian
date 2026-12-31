"""Retire Runner and the two Breadth control arms one by one. Never simulate an exit.

Runs inside the runner writer lock, next to retire_early.py (untouched). The shared
collector, the third Breadth arm, the rank comparison, Early and Stable keep running.
Each bot has its own receipt, so one ineligible or unclear bot never blocks another.
Without complete evidence a bot is simply observed further.
"""
import gzip
import os
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path
from archive import HASH, check, create, digest, encode, git, load, public, verify
from retire import persist, reread, remote
from runner_review import PREFIX, reconcile

DASH = 'paper-dashboard-data'
MIN_CLOSED = 30
# key -> breadth account name (None: the Runner ledger itself)
KEYS = {'paper': None, 'breadth-original': 'original', 'breadth-no-usd-pegs': 'noUsdPegs'}
SOURCES = ('top100-runner-paper.json', 'top100-runner-audit.json', 'top100-runner-breadth.json')


def bot(key):
    return PREFIX + key


def base(key):
    return Path('archive/paper-bots') / bot(key)


def stop(key):
    return base(key) / 'stopped.json'


def marker(key):
    return bot(key) + '-retired.json'


LEDGER = ('startedAt', 'asOf', 'cashUSDT', 'feeBpsPerSide', 'positions', 'closed', 'decisions')


def ledger(raw, key):
    """(account, summary, source) of one arm. No claim about the other, still moving files."""
    paper, audit, breadth = [load(raw[name]) for name in SOURCES]
    arm = KEYS[key]
    if arm is None:
        check(paper['sourceRevision'] == audit['sourceRevision'] and paper['asOf'] == audit['asOf'],
              'mixed comparison window')
        return paper, audit['portfolio'], paper['sourceRevision']
    return breadth['accounts'][arm], breadth['summary'][arm], breadth['sourceRevision']


def view(raw, key):
    """Live reading for the retirement decision: all inputs must belong to one cut."""
    account, summary, source = ledger(raw, key)
    breadth = load(raw[SOURCES[2]])
    check(HASH.fullmatch(source) and breadth['sourceRevision'] == source, 'mixed comparison window')
    if KEYS[key]:
        check(account['asOf'] == breadth['asOf'] and summary['closed'] == len(account['closed'])
              and summary['open'] == len(account['positions']), 'wrong breadth arm')
    return account, summary, breadth['breadthDecisions'], source


def frozen(raw, key):
    """Digest of exactly the ledger this bot owns. The other arms and the collector may move on."""
    account, summary, _ = ledger(raw, key)
    return {'account': digest(encode({k: account[k] for k in LEDGER})), 'summary': digest(encode(summary))}


def prepare(folder, key, head, rules):
    """Return (files, meta, frozen) or None while the evidence is not complete and negative."""
    raw = {name: (folder/name).read_bytes() for name in SOURCES}
    for data in raw.values():
        public(data)
    check(all(HASH.fullmatch(s) for s in (head, rules)), 'unbound source')
    try:
        account, summary, votes, source = view(raw, key)
        if any(not t.get('lastExitQuote') for t in account['positions'].values()):
            return None  # entry-book valuation is no later executable quote
        held, trades, metrics = reconcile(account, summary, votes)
    except (ValueError, KeyError, TypeError) as exc:
        print(f'{bot(key)}: journal incomplete ({exc}). Continue observing.')
        return None
    if len(trades) < MIN_CLOSED or metrics['realizedUSDT'] >= 0 or Decimal(metrics['netUSDT']) >= 0:
        return None
    files = {f'{name}.gz': gzip.compress(data, mtime=0) for name, data in raw.items()}
    files.update({'positions.json': encode(held), 'trades.json': encode(trades),
                  'metrics.json': encode(metrics)})
    meta = dict(schema=1, bot=bot(key), status='final_observations', openPositions=len(held),
                commits={DASH: head, 'spot-discovery': source, 'main': rules}, gaps=[])
    return files, meta, frozen(raw, key)


def unchanged(folder, key, receipt):
    check(receipt['bot'] == bot(key) and receipt['status'] == 'stopped' and
          HASH.fullmatch(receipt['archive']) and HASH.fullmatch(receipt['source']),
          'unknown retirement')
    now = frozen({n: (folder/n).read_bytes() for n in SOURCES}, key)
    check(receipt['files'] == now, 'frozen data changed')


def confirm(folder, vault, key):
    """The isolated archive is authoritative. Never overwrite conflicting ledgers."""
    raw = (vault/stop(key)).read_bytes()
    receipt = load(raw)
    unchanged(folder, key, receipt)
    snapshot = vault/base(key)/'final'/receipt['source']
    check(verify(snapshot, bot(key)) == (receipt['manifest'], []), 'cannot confirm archive')
    old = {n: gzip.decompress((snapshot/(n+'.gz')).read_bytes()) for n in SOURCES}
    check(frozen(old, key) == receipt['files'], 'frozen data differs from archive')
    path = folder/marker(key)
    if path.exists():
        check(path.read_bytes() == raw, 'retirement receipts disagree')
    else:
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
            tmp.write(raw)
        Path(tmp.name).replace(path)


def freeze(folder, vault, key):
    """Return True when the bot was retired (stop booking), False to keep observing."""
    if (vault/stop(key)).exists():
        confirm(folder, vault, key)
        return True
    check(not (folder/marker(key)).exists(), 'isolated receipt missing')
    head = git(folder, 'rev-parse', 'HEAD').decode().strip()
    rules = git('.', 'rev-parse', 'HEAD').decode().strip()
    prepared = prepare(folder, key, head, rules)
    if prepared is None:
        print(f'{bot(key)} not eligible for retirement. Continue observing.')
        return False
    files, meta, owned = prepared
    path = base(key)/'final'/head
    sha, gaps = create(vault/path, bot(key), files, meta)
    check(not gaps, 'incomplete archive')
    if git(vault, 'status', '--porcelain', '--', str(path)):
        commit = persist(vault, path, f'Verify final {bot(key)} journal before retirement (#3236)')
    else:
        commit = git(vault, 'rev-parse', 'HEAD').decode().strip()
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)/'copy'
        reread(copy, vault, commit, path)
        check(verify(copy/path, bot(key)) == (sha, []), 'readback mismatch')
        archived = {n: gzip.decompress((copy/path/(n+'.gz')).read_bytes()) for n in SOURCES}
        check(frozen(archived, key) == owned, 'ledger mismatch')
    latest = remote(folder, 'refs/heads/'+DASH)
    newest = {n: git(folder, 'cat-file', 'blob', latest+':'+n) for n in SOURCES}
    check(frozen(newest, key) == owned, 'new comparison data')
    receipt = dict(bot=bot(key), status='stopped', archive=commit, manifest=sha, source=head, files=owned)
    unchanged(folder, key, receipt)
    (vault/stop(key)).parent.mkdir(parents=True, exist_ok=True)
    (vault/stop(key)).write_bytes(encode(receipt))
    final = persist(vault, stop(key), f'Record {bot(key)} retirement after verified archival (#3236)')
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)/'copy'
        reread(copy, vault, final, base(key))
        check((copy/stop(key)).read_bytes() == encode(receipt), 'receipt readback failure')
        confirm(folder, copy, key)
    return True


def run(folder, vault, keys=tuple(KEYS)):
    """Isolate every bot. 'hold' (unclear archive state) pauses only that bot's bookings."""
    retired, hold = [], []
    for key in keys:
        try:
            if freeze(folder, vault, key):
                retired.append(key)
        except (ValueError, KeyError, OSError, TypeError, subprocess.CalledProcessError) as exc:
            print(f'{bot(key)}: archive state unclear, bookings paused: {exc}', file=sys.stderr)
            hold.append(key)
    return retired, hold


if __name__ == '__main__':
    done, paused = run(Path('published'), Path('selective-vault'))
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            print('retired=' + ','.join(done + paused), file=output)
    sys.exit(1 if paused else 0)
