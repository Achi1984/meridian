"""Public pre-stop checkpoints. No GitHub writes, dispatches, private feeds or shell commands."""
import argparse
import gzip
import io
import re
import subprocess
from collections import Counter
from math import fsum
from pathlib import Path

from archive import HASH, create, digest, encode, git, load, public, utc, verify
from evidence import check, stats

MAIN = '5f77d696ba6cd245765d3b8f6d72b233de06920b'
MAKER = 'v12-maker108'
WINNERS = 'v12-winners140'
PINS = {
    MAKER: ('7166c18dc813dce1e1937e3749ac2302e49c168a',
            'b418cb0547a7b6cbe5212f25721210a39eb5ee48', 'state.json'),
    WINNERS: ('f151b37391c9d405117e6b98bf8f188296284671',
              'ecbca3028efbc57e0c358f908423b00d0f6d7571', 'maker136.json'),
}
ENTRY_FEE = .0002
EXIT_FEE = .0007


def snapshot(s):
    check(s['live'] is False and s['version'] == 'V12.103' and s['mode'] == 'maker'
          and s['role'] == 'paper' and s['initial'] == 5000 and s['minutes'] == 480,
          'wrong simulated account')
    check(not s['positions'].keys() & s['pending'].keys(), 'overlap')
    opened = []
    for coin, p in sorted(s['positions'].items()):
        check(p['mark'] > 0 and p['qty'] > 0 and p['entry'] > 0
              and abs(p['amount'] - p['entry'] * p['qty']) < 1e-7, 'unverified quantity or mark')
        value = p['mark'] * p['qty'] * (1 - EXIT_FEE)
        net = value - p['amount'] * (1 + ENTRY_FEE) - p['funding']
        opened.append(dict(coin=coin, status='bei Stopp offen', at=s['observed_until'],
                           qty=p['qty'], mark=p['mark'], entry=p['entry'], netValueUSDT=value,
                           fundingPaidUSDT=p['funding'], netPnlUSDT=net))
    free = s['cash'] - fsum(order['amount'] * (1 + ENTRY_FEE) for order in s['pending'].values())
    equity = s['cash'] + fsum(p['netValueUSDT'] for p in opened)
    net = s['realized'] + fsum(p['netPnlUSDT'] for p in opened)
    check(abs(equity - s['equity']) < 1e-7 and abs(net - s['net']) < 1e-7
          and abs(free - s['free']) < 1e-7 and abs(equity - 5000 - net) < 1e-7,
          'ledger does not reconcile')
    return opened


def states(repo, branch):
    pin, first, path = PINS[branch]
    commits = git(repo, 'log', '--format=%H', '--no-abbrev', '--raw', pin, '--', path)
    refs = []
    for line in commits.decode().splitlines():
        if HASH.fullmatch(line):
            revision = line
        if line.startswith(':'):
            _, mode, _, oid, status, filename = line.split()
            check(mode == '100644' and status in ('A', 'M') and path == filename, 'abnormal history')
            refs.append((revision, oid))
    refs.reverse()
    check(refs[0][0] == first and refs[-1][0] == pin, 'incomplete checkpoint history')
    buf = io.BytesIO(subprocess.check_output(
        ['git', '--no-replace-objects', '-C', str(repo), 'cat-file', '--batch'],
        input=b''.join(oid.encode() + b'\n' for _, oid in refs)))
    out = io.BytesIO()
    index, exits = [], []
    previous = None
    with gzip.GzipFile(fileobj=out, mode='wb', mtime=0) as stream:
        offset = 0
        for revision, oid in refs:
            actual, kind, size = buf.readline().decode().split()
            check(actual == oid and kind == 'blob' and 0 < int(size) <= 1024 * 1024, 'invalid object')
            raw = buf.read(int(size))
            check(buf.read(1) == b'\n', 'truncated checkpoint')
            d = load(raw)
            if branch == WINNERS:
                check(d['version'] == 'V12.136' and d['source'] == 'independent_shadow',
                      'wrong repricing experiment')
                s = d['engine']
            else:
                s = d
            snapshot(s)
            index.append(dict(commit=revision, blob=oid, sha256=digest(raw), offset=offset,
                              bytes=len(raw), asOf=s['observed_until']))
            stream.write(raw)
            offset += len(raw)
            if previous is None:
                check(s['closed'] == 0, 'account start absent')
            else:
                coins = sorted(set(previous['positions']) - set(s['positions']))
                change = s['realized'] - previous['realized']
                check(s['start'] == previous['start'] and s['observed_until'] >= previous['observed_until']
                      and s['closed'] - previous['closed'] == len(coins), 'unexplained exits')
                if coins:
                    exits.append(dict(coins=coins, commit=revision, cutoff=s['observed_until'],
                                      priorPositions={c: previous['positions'][c] for c in coins},
                                      combinedNetUSDT=change))
                else:
                    check(abs(change) < 1e-7, 'unexplained PnL')
            previous = s
    check(abs(fsum(e['combinedNetUSDT'] for e in exits) - s['realized']) < 1e-7, 'missing exits')
    return {'history/checkpoints.bin.gz': out.getvalue(), 'history/index.json': encode(index),
            'history/exit-groups.json': encode(exits)}, d, s, exits


def build(repo, db, branch):
    files, checkpoint, s, exits = states(db, branch)
    pin, _, path = PINS[branch]
    opened = snapshot(s)
    files['positions.json'] = encode(opened)
    files['pending.json'] = encode(s['pending'])
    modules = ['maker108']
    workflow = 'maker108.yml'
    if branch == WINNERS:
        modules += ['maker134', 'maker136', 'winners140', 'paper133']
        workflow = 'winners140.yml'
    paths = ['.github/workflows/' + workflow, 'scripts/maker108/top50.json']
    for module in modules:
        prefix = 'scripts/' + module
        paths.extend(f for f in git(repo, 'ls-tree', '-r', '--name-only', MAIN, '--', prefix)
                     .decode().splitlines() if re.fullmatch(prefix + '/((?!test_)[a-z0-9_]+[.]py|README[.]md)', f))
    for f in paths:
        raw = git(repo, 'cat-file', 'blob', MAIN + ':' + f)
        public(raw)
        files['rules/' + f] = raw
    events = []
    allowed = {'Dashboard.md', path}
    allowed |= {'depth.json'} if branch == MAKER else {'README.md', 'portfolio.json', 'report.json'}
    names = git(db, 'ls-tree', '-r', '--name-only', pin).decode().splitlines()
    check(allowed <= set(names), 'missing branch output')
    for f in names:
        check(f in allowed or branch == MAKER and re.fullmatch('events/[0-9]+-[0-9]+[.]json', f),
              'unapproved file')
        data = git(db, 'cat-file', 'blob', pin + ':' + f)
        files['source/' + branch + '/' + f] = data
        if f.endswith('.json'):
            payload = load(data)
            if f.startswith('events/'):
                events.extend(payload)
        else:
            public(data)
    check(load(files['source/' + branch + '/' + path]) == checkpoint, 'wrong final snapshot')
    metrics = dict(closed=s['closed'], realizedUSDT=s['realized'], netUSDT=s['net'], equityUSDT=s['equity'],
                   pending=len(s['pending']), open=len(opened), missed=s['missed'], feesUSDT=s['cost'],
                   fundingPaidUSDT=s['funding'], stressNetUSDT=s['equity_stress'] - s['initial'])
    gaps = ['Laufender Prüfstand. Actions-Artefakte separat sichern und vor einem Stopp neu prüfen.']
    if branch == MAKER:
        fees = stats([e['net'] for e in events if e['action'] == 'exit'])
        counts = Counter(e['action'] for e in events)
        check(abs(fees['realizedUSDT'] - s['realized']) < 1e-7 and fees['closed'] == s['closed']
              and counts['post'] == s['orders'] and counts['fill'] == s['fills']
              and counts['expired'] == s['expired'] and counts['blocked'] == s['blocked'],
              'maker events incomplete')
        metrics.update(profitFactor=fees['profitFactor'], events=counts)
        title = 'V12.103 · Passive Reversal-Einstiege'
        note = ('Nach bestätigter Umkehr wartet ein Limit auf beobachtete Verkäufe. '
                'Die Gewinne der Abschlüsse deckten die Verluste nach Kosten nicht. '
                'Auch die zwei offenen Gewinne gleichen das Minus nicht aus. '
                'Künftig Warteschlange und Ausstiegsrisiko getrennt untersuchen.\n\n'
                'maker108.yml liefert zugleich depth.json für V12.144 und Ereignisse für '
                'Winners. Für eine Trennung müssen die öffentlichen Kontrollmessungen '
                'und das Ablehnungsarchiv erhalten bleiben.')
    else:
        grouped = [x for x in exits if len(x['coins']) > 1]
        rows = checkpoint['rows']
        report = load(files['source/' + branch + '/report.json'])
        check(report['mode'] == 'read_only_paper_snapshot' and report['shadow']['valued'] == 0
              and report['shadow']['blocks'] == len(rows), 'shadow report changed')
        metrics = dict(controlEngine=metrics, controlMultiExits=len(grouped),
                       repricingCounts=Counter(r['status'] for r in rows),
                       repricingValued=0, repricingNetUSDT=None)
        gaps.append('Ein gemeinsamer Kontrollausstieg mit zwei Coins. Keine Einzel-PnL ohne Rohbeleg.')
        title = 'V12.136 · Separate Beobachtung im Winners-Bericht'
        note = ('Ein späteres passives Limit könnte nach abgelehntem Einstieg besser abschneiden. '
                'Die separat beobachtete V12.103-Kontrolle verlor nach Kosten. '
                'Für die Preisänderung selbst fehlt jede vollständige Bewertung. '
                'Das enge Zeitfenster für den Ausstiegsbeleg war bei 30 Ausführungen verpasst. '
                'Zuerst die pünktliche Messung nachweisen.\n\n'
                'winners140.yml veröffentlicht auch 25 Konten, Diagnostik und den virtuellen '
                'V12.145-Index. Die Kontrolle, die Neubepreisung und der Index bleiben getrennt. '
                'Kein Profitfaktor aus zeitgleich gebuchten Sammelabschlüssen.')
    files['metrics.json'] = encode(metrics)
    files['summary.md'] = (f'# {title}\n\n{utc(s["start"])} – {utc(s["observed_until"])}\n\n'
                           f'{note}\n\n{metrics.get("controlEngine", metrics)["closed"]} Abschlüsse, '
                           f'{s["realized"]:+.2f} USDT realisiert und {s["net"]:+.2f} USDT insgesamt. '
                           f'{len(opened)} offene Positionen mit Ausstiegsreserve. '
                           f'{len(s["pending"])} vorgemerkte Limits zählen nicht als Ausführung.\n\n'
                           + '\n'.join(gaps) + '\n').encode()
    return files, dict(schema=1, bot=branch, fromUTC=utc(s['start']), toUTC=utc(s['observed_until']),
                       commits={'main': MAIN, branch: pin}, openPositions=len(opened), gaps=gaps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path('.'))
    parser.add_argument('--states', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    for branch in PINS:
        folder = args.output / 'archive' / 'paper-bots' / branch / 'core'
        check(not any(p.is_symlink() for p in [folder, *folder.parents]), 'unsafe parent')
        if args.verify:
            sha, gaps = verify(folder, branch)
        else:
            sha, gaps = create(folder, branch, *build(args.repo, args.states or args.repo, branch))
        print(branch, sha, 'gaps', len(gaps))


if __name__ == '__main__':
    main()
