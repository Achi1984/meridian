"""One immutable QF131 window. No inference from partial fills or missing prices."""
from collections import Counter
from math import fsum
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ('qf141','qf151','qf161','qf171')]
import stability
from gaps import grid, weeks
from timing import monitor
from execution import detail, equivalent


def key(e):
    return (e['phase'],e['arm'],e['bar'],e['position_side'],e['model_seen'])


def evaluate_case(e, source, position, books):
    if (key(e) != key(source) or e['selection'] != 'first'
            or source['selection'] != 'first'):
        raise ValueError('source join')
    case = detail(e,position,books)
    case['sync'] = source['status']
    if source['status'] != 'paired':
        case['effect'] = None
        return case
    ref = e['windows']['journal']['strict']
    if (case['effect'] is None or case['contracts'] != source['contracts']
            or any(source[k] != ref[k] for k in ('early','late'))
            or position.get('exit_known') != source.get('verified_at')
            or type(source.get('verified_at')) is not int):
        raise ValueError('invalid synchronized comparison')
    equivalent(case['effect']['delta'],source['delta'])
    return case


def consolidate(audit, sync, positions, rows, books):
    by_key = {key(e):e for e in sync['events']}
    expected = [key(e) for e in audit['exits'] if e['provisional']]
    if (sync['end'] != audit['end'] or len(by_key) != len(sync['events'])
            or len(expected) != len(by_key) or set(expected) != set(by_key)):
        raise ValueError('inconsistent observation sets')
    phases = stability.report(audit)['portfolio']
    supplemental = {r['source'] for r in books if 'trigger' in r}
    out = {}
    for phase,p in phases.items():
        lo,hi = p['begin'],p['end']
        base,common = grid(rows,books,lo,hi)
        if base['coverage'] != audit['portfolio'][phase]['coverage']:
            raise ValueError('coverage mismatch')
        timing = monitor(rows,books,lo,hi,supplemental)
        events = [e for e in audit['exits'] if e['phase']==phase]
        cases = [evaluate_case(e,by_key[key(e)],positions[e['arm'],e['position_start']],books)
                 for e in events if e['selection']=='first']
        accepted = [c['effect'] for c in cases if c['effect'] is not None]
        sums = ({k:fsum(v[k] for v in accepted) for k in accepted[0]} if accepted else None)
        complete = (p['portfolio_delta'] is not None and len(accepted)==len(cases)
                    and bool(accepted))
        if complete:
            equivalent(sums['delta'],p['portfolio_delta'])
        blocks = weeks(lo,hi,common,p,True,events)
        for label,w in blocks.items():
            group = [c for c in cases if stability.label(stability.monday(c['bar']))==label]
            w['synchronized_pairs'] = sum(c['effect'] is not None for c in group)
            if w['synchronized_pairs'] != len(group):
                w['blocked'].append('sync_or_depth_failure')
            if not complete and 'incomplete_portfolio' not in w['blocked']:
                w['blocked'].append('incomplete_portfolio')
        out[phase] = dict(begin=lo,end=hi,common=base['common'],requests=base['book_requests'],
            timing=timing, synchronization=sync['coverage'][phase], weeks=blocks,
            selection=p['selection'], unresolved=p['unresolved'], cases=cases,
            exclusion_counts=dict(Counter(c['sync'] for c in cases if c['effect'] is None)),
            accepted=len(accepted), paired_only=sums, portfolio_delta=sums['delta'] if complete else None,
            weekly_stability=p['stability'] if complete else None)
    return dict(pins=audit['pins'], phases=out, funding_difference=None, actual_fills=None)
