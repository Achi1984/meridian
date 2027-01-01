"""Reproduce the two independent implementations' synthetic arithmetic check.

Usage: python3 pt_crosscheck.py /path/to/paired_reference.py [--claude /path/to/pt_counter.py]
Reference must be the exact inspected Copilot intermediate PR #3140 file at
06cf31a039cdbef2cf74a811e1c175b0fb1fbcff. No network or dependency on that branch.
"""
import argparse
from datetime import datetime, timezone
from decimal import Decimal as D
import hashlib
import importlib.util
import math
from pathlib import Path
import sys

import pt01_02 as ours
from closed_candle_confluence import DAY_MS, snapshot
from test_pt01_02 import case

REFERENCE_SHA = 'a9db74f9d9890745bc1a74329d82cd8d4f60f990adaf18278f44b21b8a7cac7d'
CLAUDE_SHA = 'f780757ed2665f714120fae15da708a276cc61b353524d7cc13713271f883f4a'


def load_verified(path, sha, name):
    p = Path(path).resolve()
    if hashlib.sha256(p.read_bytes()).hexdigest() != sha:
        raise ValueError('reference must match reviewed pinned source hash')
    spec = importlib.util.spec_from_file_location(name, p)
    ref = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = ref
    spec.loader.exec_module(ref)
    return ref


def shared_cases():
    return [case(side=(-1 if i%2 else 1), score_pass=(i%3!=0),
                 move=i-3, shift=-7*i*DAY_MS, funding=(-.1 if i%2 else .05))
            for i in range(7)]


def verify(path):
    ref = load_verified(path, REFERENCE_SHA, 'paired_reference_verified')
    r = ours.compare(shared_cases(), data_kind='synthetic')
    if r['status'] != 'SYNTHETIC_ONLY':
        raise AssertionError('paired fixture incomplete')
    ops = [ref.Opportunity(x['id'], datetime.fromtimestamp(x['decision_ms']/1000,tz=timezone.utc),True) for x in r['rows']]
    def ds(arm):
        return [ref.Decision(x['id'],'SKIP') if x['labels'][arm]=='SKIP' else
                ref.Decision(x['id'],'EXECUTED',D(str(x['fills']['gross_mid_pnl'])),
                             D(str(x['fills']['fees'])),D(str(x['fills']['friction']-x['fills']['fees'])),
                             D(str(-x['fills']['funding'])),
                             datetime.fromtimestamp(x['fills']['exit_ms']/1000,tz=timezone.utc))
                for x in r['rows']]
    checks = 0
    def eq(a,b):
        nonlocal checks
        if abs(float(a)-float(b)) >= 1e-8:
            raise AssertionError((a,b))
        checks += 1
    for ablation in ours.ARMS[2:]:
        cross = ref.compare(ops, {'BOS':ds('BOS'),'Score':ds('SCORE'),'Ablation':ds(ablation)})
        for own,other in [('BOS','BOS'),('SCORE','Score'),(ablation,'Ablation')]:
            am,cm = r['arms'][own],cross['base']['arms'][other]
            for a,b in [('net_usdt','net'),('trades','trades'),('opportunities','opportunities'),
                        ('net_per_opportunity','per_opportunity'),('realized_exit_sequence_dd_usdt','max_drawdown')]:
                eq(am[a],cm[b])
            # Reference doubles fees/slippage (includes our spread/friction).
            # Our protocol additionally doubles only adverse funding.
            adverse = sum(min(x['fills']['funding'],0) for x in r['rows'] if x['labels'][own]!='SKIP')
            eq(am['net_2x_usdt'],float(cross['double_fees_slippage']['arms'][other]['net'])+adverse)
            for a,b in [('without_best_5_bos_trades','without_top_five_trades'),('without_best_5_bos_weeks','without_top_five_weeks')]:
                eq(r['stress'][a]['arms'][own]['net_usdt'],cross[b]['arms'][other]['net'])
        if set(cross['omitted_trade_opportunity_ids'])!=set(r['stress']['without_best_5_bos_trades']['removed_ids']):
            raise AssertionError('different trade removals')
        checks += 1
    print(f'{checks} numerical/subset cross-checks passed; same seven synthetic opportunities, four ablations; funding stress convention normalized.')
    return checks


def verify_claude(path):
    cl = load_verified(path, CLAUDE_SHA, 'pt_counter_verified')
    cases = shared_cases()
    r = ours.compare(cases, data_kind='synthetic')
    u, checks = [], 0
    for c,row in zip(cases,r['rows']):
        p = snapshot(c.candles,decision_ms=c.decision_ms,data_kind='synthetic',venue=c.venue,instrument=c.instrument)
        f = p[row['side'].lower()+'_factors']
        o = cl.Opp(row['id'],row['decision_ms'],(f['prior_range_break'],*(f[k] for k in ours.FACTORS)),row['fills']['net'])
        u.append(o)
        if cl.pt01(o)!=(row['labels']['SCORE']!='SKIP'):
            raise AssertionError('Claude score mismatch')
        checks += 1
        for i,arm in enumerate(ours.ARMS[2:],1):
            if cl.pt02(o,i)!=(row['labels'][arm]!='SKIP'):
                raise AssertionError('Claude ablation mismatch')
            checks += 1
    for arm,rule in [('SCORE',cl.pt01),*((arm,lambda o,i=i:cl.pt02(o,i)) for i,arm in enumerate(ours.ARMS[2:],1))]:
        a,b = cl.evaluate(u,rule),r['arms'][arm]
        if not math.isclose(a['taken_net'],b['net_usdt'],abs_tol=1e-8) or not math.isclose(a['net_per_opp'],b['net_per_opportunity'],abs_tol=1e-8):
            raise AssertionError('Claude net mismatch')
        checks += 2
    print(f'{checks} Claude factor/aggregate checks passed on complete evidence only; no cluster reallocation.')
    return checks


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference')
    parser.add_argument('--claude')
    args=parser.parse_args()
    verify(args.reference)
    if args.claude:
        verify_claude(args.claude)
