"""Reproduce the eight interim balances. This never writes to the paper producers."""
import sys
from pathlib import Path
from archive import encode, load, public, record, check
from btc_review import check_books
from maker_review import snapshot
from runner_review import reconcile

DASH = 'paper-dashboard-data'
MAKER = 'v12-maker108'
WINNERS = 'v12-winners140'
PATHS = {
    DASH: ['top100-runner-' + k + '.json' for k in (
        'paper', 'audit', 'breadth', 'early-state', 'early', 'capacity', 'rank-comparison'
    )] + ['btc-entry-quartile-forward.json', 'btc-direction-forward.json'],
    MAKER: ['state.json', 'depth.json', 'Dashboard.md', 'events/52915928462-1.json'],
    WINNERS: ['maker136.json', 'portfolio.json', 'report.json', 'Dashboard.md'],
}


def balances(data):
    d = data[DASH]
    read = lambda k: d['top100-runner-' + k + '.json']
    b = read('breadth')
    cut = b['sourceRevision']
    check(cut == read('paper')['sourceRevision'] == read('audit')['sourceRevision']
          == read('capacity')['sourceRevision'] == read('early')['latestScan']['sourceRevision'],
          'different discovery revisions')
    arms = {
        'Runner': (read('paper'), read('audit')['portfolio']),
        'Early': (read('early-state')['account'], read('early')['portfolio']),
        **{'Breadth/' + k: (b['accounts'][k], b['summary'][k]) for k in ('original', 'noUsdPegs')}
    }
    out = {}
    for key, (account, report) in arms.items():
        check(account['asOf'] == (read('early') if key == 'Early' else read('audit') if key == 'Runner' else b)['asOf'], 'mixed runner cut')
        held, trades, metrics = reconcile(account, report, b['breadthDecisions'], checkpoint=True)
        out[key] = dict(closed=len(trades), realizedUSDT=metrics['realizedUSDT'], open=len(held),
                        entryMarks=sum(m['source'] == 'entry_round_trip' for m in report['marks'].values()))
    for key, state in [('Maker108', data[MAKER]['state.json']),
                       ('V12.136', data[WINNERS]['maker136.json']['engine'])]:
        positions = snapshot(state)
        out[key] = dict(closed=state['closed'], realizedUSDT=state['realized'], open=len(positions),
                        pending=len(state['pending']))
    direction = d['btc-direction-forward.json']
    metrics = check_books(d['btc-entry-quartile-forward.json'], direction, checkpoint=True)
    for k in ('original', 'quartile'):
        book = direction['matchedAccounts'][k]
        out['BTC/' + k] = dict(closed=metrics[k]['closed'], realizedUSDT=book['realizedNetUSDT'],
                               open=int(bool(book['openSide'])), markedUSDT=book['openNetUSDT'])
    return out


def describe(folder):
    files, data = {}, {}
    for branch, paths in PATHS.items():
        data[branch] = {}
        for name in paths:
            key = branch + '/' + name
            p = folder / key
            check(not any(q.is_symlink() for q in (p, *p.parents)), 'symlink in checkpoint')
            raw = p.read_bytes()
            files[key] = record(raw)
            if name.endswith('.json'):
                data[branch][name] = load(raw)
            else:
                public(raw)
    return dict(schema=1, status='interim', files=files, accounts=balances(data))


MANIFEST_SHA256 = 'd616f794be6776242cbe88b4ed3985cff842832867257810300dbb266e71a5db'


def verify_checkpoint(folder):
    manifest = folder / 'manifest.json'
    check(not manifest.is_symlink(), 'unsafe manifest')
    raw = manifest.read_bytes()
    check(record(raw)['sha256'] == MANIFEST_SHA256, 'unexpected manifest')
    expected = load(raw)
    expected.pop('commits')
    expected.pop('gaps')
    check(describe(folder) == expected, 'checkpoint data or balance mismatch')
    # These are the two exact main-run ZIPs. Older artifacts require separate inventory.
    for aid, sha in (
        (18309083089, '534bc4efb8714fa1b4f846f6083b3298d2d472517dc06d4fb437285e3b0e8e7d'),
        (18308374605, '12d25bd0d6cfe42fb1e43204ef37b013532f028a78b96fa7369732f0ba96514b'),
    ):
        path = folder / 'supplements' / f'{aid}.zip'
        check(not path.is_symlink() and not path.parent.is_symlink()
              and record(path.read_bytes())['sha256'] == sha, 'unexpected supplement')
    from winners_evidence import validate_zip
    winner = folder / 'supplements' / '18308374605.zip'
    verified = validate_zip(winner.read_bytes(), 'sha256:12d25bd0d6cfe42fb1e43204ef37b013532f028a78b96fa7369732f0ba96514b')
    account = expected['accounts']['V12.136']
    check(all(verified[k] == account[k] for k in ('closed', 'open')),
          'Winners supplement does not match checkpoint')
    return expected['accounts']


if __name__ == '__main__':
    print(encode(verify_checkpoint(Path(sys.argv[1]))).decode(), end='')
