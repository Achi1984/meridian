"""Offline per-ID stop gate for Maker108 and V12.136. Reads one dossier, writes nothing.

It never decides to stop a job, starts no agent, places no order and touches no data branch.
It only lists the blockers that keep a single ID from leaving the running paper operation.
"""
import json
import sys
from hashlib import sha256
from math import fsum, isfinite
from pathlib import Path

from evidence import check

MAKER, WINNERS = 'Maker108', 'V12.136'
# What each writer also feeds. Without its own preserved collector the ID stays running.
PROFILES = {
    MAKER: dict(writer='maker108.yml',
                shared=('depth', 'rejections', 'maker136', 'winners_collector', 'other_accounts')),
    WINNERS: dict(writer='winners140.yml',
                  shared=('depth', 'rejections', 'maker136', 'winners_collector', 'other_accounts')),
}
SAMPLE = 20
TOLERANCE = 1e-7


def ids(values, name):
    check(isinstance(values, list) and all(type(i) is int and i > 0 for i in values)
          and len(set(values)) == len(values), name + ' invalid')
    return set(values)


def number(value, name):
    check(type(value) in (int, float) and isfinite(value), name + ' is not a finite number')
    return float(value)


def sample_ids(population, seed, size=SAMPLE):
    """Deterministic spot check: same seed and population give the same IDs."""
    ranked = sorted(population, key=lambda i: sha256(f'{seed}:{i}'.encode()).hexdigest())
    return sorted(ranked[:min(size, len(ranked))])


def coverage(d, blockers):
    listed, stored = ids(d['listed'], 'listed'), ids(d['stored'], 'stored')
    expired, rejected = ids(d['expired'], 'expired'), ids(d['rejected'], 'rejected')
    if not listed:
        blockers.append('ZIP: keine Inventarliste')
    if listed - stored - expired - rejected:
        blockers.append(f'ZIP: {len(listed - stored - expired - rejected)} gelistet, nicht gesichert')
    if expired - stored:
        blockers.append(f'ZIP: {len(expired - stored)} abgelaufen ohne Kopie')
    if rejected - stored:
        blockers.append(f'ZIP: {len(rejected - stored)} abgewiesen ohne Ersatz')
    if stored - listed:
        blockers.append(f'ZIP: {len(stored - listed)} gesichert ohne Inventareintrag')
    return stored & listed


def history(d, blockers):
    index, final = d['index'], d['account']
    check(isinstance(index, list), 'index invalid')
    if not index:
        blockers.append('Historie: keine Checkpoints')
        return
    times = [number(e['asOf'], 'asOf') for e in index]
    if times != sorted(times):
        blockers.append('Historie: Checkpoints nicht zeitlich geordnet')
    if len({e['sha256'] for e in index}) != len(index):
        blockers.append('Historie: doppelte Checkpoint-Prüfsumme')
    if abs(fsum(number(x, 'exit') for x in d['exitNets']) - number(final['realized'], 'realized')) > TOLERANCE:
        blockers.append('Historie: Ausstiege ergeben nicht das realisierte Ergebnis')
    if len(d['exitNets']) != final['closed']:
        blockers.append('Historie: Zahl der Ausstiege weicht von den Abschlüssen ab')


def costs(d, blockers):
    for key in ('feesUSDT', 'fundingPaidUSDT', 'stressNetUSDT'):
        if d['costs'].get(key) is None:
            blockers.append('Kosten: ' + key + ' fehlt')
        else:
            number(d['costs'][key], key)


def results(d, blockers):
    a = d['account']
    realized, net = number(a['realized'], 'realized'), number(a['net'], 'net')
    if net >= 0 or realized >= 0:
        blockers.append('Ergebnis: beide Nettoergebnisse müssen negativ sein')
    if type(a['closed']) is not int or a['closed'] < 30:
        blockers.append('Historie: weniger als 30 bestätigte Abschlüsse')
    stated = d['negatives']
    # Losses must be stated, never netted away or omitted.
    if stated.get('realizedNegative') is not (realized < 0) or stated.get('netNegative') is not (net < 0):
        blockers.append('Ergebnis: negative Werte nicht ausdrücklich ausgewiesen')
    if a['open'] and not d.get('openNotSold'):
        blockers.append('Ergebnis: offene Positionen nicht als offen erfasst')


def spot(d, blockers, stored):
    s = d['sample']
    want = sample_ids(stored, s.get('seed'))
    if not want:
        blockers.append('Stichprobe: nichts zu prüfen')
    elif sorted(s['checked']) != want or set(s['checked']) - set(s['matched']):
        blockers.append('Stichprobe: nicht vollständig oder nicht übereinstimmend')


def readback(d, blockers):
    r = d['readback']
    if not (r['verified'] is True and r['manifest'] and r['manifest'] == r['remoteManifest']):
        blockers.append('Rücklesen: Manifest aus Git stimmt nicht überein')


def lock(d, profile, blockers):
    k = d['lock']
    if k.get('writer') != profile['writer']:
        blockers.append('Sperre: falscher Schreiber')
    if not (k.get('held') is True and k.get('restartBlocked') is True):
        blockers.append('Sperre: Schreibsperre oder Wiederanlaufsperre nicht belegt')
    for name in profile['shared']:
        if d['separate'].get(name) is not True:
            blockers.append('Getrennt: ' + name + ' nicht separat gesichert')


def assess(d):
    """Return blockers for one ID. Empty list means only that this gate has no objection."""
    profile = PROFILES[d['id']]
    blockers = []
    stored = coverage(d['zips'], blockers)
    history(d, blockers)
    costs(d, blockers)
    results(d, blockers)
    spot(d, blockers, stored)
    readback(d, blockers)
    lock(d, profile, blockers)
    return dict(id=d['id'], writer=profile['writer'], blockers=blockers, stopPrepared=not blockers)


def main(path):
    out = [assess(d) for d in json.loads(Path(path).read_text())]
    check(len(out) == 2 and {o['id'] for o in out} == {MAKER, WINNERS}, 'both IDs must be assessed separately')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return out


if __name__ == '__main__':
    main(sys.argv[1])

