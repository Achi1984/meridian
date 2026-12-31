"""Public, offline-capable reservations and order book evidence. No orders."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import time
from reserve import compare
import ledger
from pair import asset, CAP
from archive import collect
from quality import select
from depth import assess

MIN=60000


def timeliness(t):
    """Retrospective classification only, never used to change an allocation."""
    when=t['entry_known']
    if when is None:
        return 'unknown'
    if 'end' not in t:
        return 'open_in_journal'
    if when>=t['end']:
        return 'ended'
    if t['arm']=='WLD' and when>=t['exit_bar_ms']:
        return 'inside_exit_bar'
    return 'before_exit_bar'


def execute(trades,opens,pins,rows):
    result=compare(trades,opens)
    book={(x['arm'],x['start']):x for x in trades+list(opens.values())}
    indexed=defaultdict(list)
    wanted={x[f]//MIN*MIN for x in book.values() for f in ('entry_known','exit_known')
            if x.get(f) is not None}
    def retain(stream):
        for r in stream:
            if r['ms'] in wanted:
                indexed[r['ms']].append(r)
            yield r
    selected,duplicates=select(retain(rows))
    # A book snapshot is never spent twice. Reserve whole timestamp/asset
    # buckets in advance. Even an ambiguous collision cannot prove both fills.
    uses=Counter()
    for d in result['decisions']:
        if d['reserved']:
            t=book[d['arm'],d['start']]
            for field in ('entry_known','exit_known'):
                if t.get(field) is not None:
                    uses[asset(t['arm']),t[field]//MIN]+=1

    def quote(t,action,n,contracts=None):
        rx=t[action+'_known']
        if rx is None:
            return dict(status='unknown_receipt')
        if uses[asset(t['arm']),rx//MIN]>1:
            return dict(status='shared_book_unresolved')
        return assess(indexed[rx//MIN*MIN],t['arm'],action,t['side'],rx,n,t[action],contracts=contracts)

    timing=defaultdict(Counter)
    statuses=Counter()
    pairs=0
    for d in result['decisions']:
        t=book[d['arm'],d['start']]
        d['timing']=timeliness(t)
        timing[t['arm']][d['timing']]+=1
        statuses[d['status']]+=1
        if not d['reserved']:
            continue
        entry=quote(t,'entry',d['reserved'])
        d['entry_book']=entry
        if 'end' not in t:
            continue
        if entry['status']!='quoted':
            d['exit_book']=dict(status='unknown_entry_quantity')
        else:
            d['exit_book']=quote(t,'exit',d['reserved'],entry['contracts'])
            if d['exit_book']['status']=='quoted' and d['timing']=='before_exit_bar':
                pairs+=1
    # Plumbing check independent of journal events. Only the original
    # QF71 test notionals, never substituted for a missing event quote.
    probes={}
    for arm,n in [('ALGO-120',CAP),('WLD',100.)]:
        symbol=asset(arm)
        counts=Counter()
        for ms,row in selected.items():
            mark=row['obs'].get(symbol+':mark',{})
            if not ms<=mark.get('asof',-1)<=mark.get('received',-1)<ms+MIN:
                counts['missing_mark']+=1
                continue
            q=assess([row],arm,'entry',1,ms,n,mark['mark'])
            counts[q['status']]+=1
        probes[symbol]=dict(counts)
    result.update(technical_probes=probes,pins=pins,timing=dict(timing),admission=dict(statuses),
                  book_minutes=len(selected),duplicate_minutes=duplicates,
                  first_minute=min(selected,default=None),last_minute=max(selected,default=None),
                  quoted_roundtrips=pairs,exchange_fills=None,verified_return=None)
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--journal',type=Path,help='verified QF91 audit.json')
    cli.add_argument('--samples',type=Path,nargs='+')
    cli.add_argument('--scheduled',action='store_true')
    args=cli.parse_args()
    if args.scheduled and (args.samples or args.journal):
        cli.error('scheduled inputs must come from GitHub')
    if args.journal:
        data=json.loads(args.journal.read_text())
        snapshot=data['journal'],data['opens'],data['pins']
    else:
        snapshot=ledger.snapshot()
    if args.scheduled:
        rows=collect(time.time_ns()//1000000//MIN*MIN)
    else:
        rows=(json.loads(line) for path in args.samples or [] for line in path.read_text().splitlines())
    print(json.dumps(execute(*snapshot,rows),allow_nan=False,indent=2))
