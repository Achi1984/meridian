"""Paired counterfactual on baseline entry sizes. Keep sizing effects separate."""
import csv,math,sys
from collections import defaultdict
from pathlib import Path
from engine import save, day
from trades81 import rounded


def journal(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def attribute(folder):
    groups=defaultdict(list)
    for x in journal(folder/'decisions.csv'):
        groups[x['era'],x['bp']].append(x)
    for (era,bp),entries in sorted(groups.items()):
        def read(name):
            return journal(folder/f'{name}_{era}_{bp}.csv')
        old,new=read('fixed'),read('exit')
        base={(r['symbol'],r['entry']):r for r in old if r['sleeve']=='long'}
        if len(entries)!=len(base):
            raise ValueError('unmatched entries')
        changed=[]
        for x in entries:
            r=base[x['symbol'],x['entry']]
            v,w=float(x['old_ret']),float(x['new_ret'])
            if abs(v*float(r['size'])-float(r['pnl']))>1e-6:
                raise ValueError('unmatched pnl')
            if int(x['old_end'])>int(x['new_end']):
                changed.append((v,w,(w-v)*float(r['size'])))
        net_diff=math.fsum(float(r['pnl']) for r in new)-math.fsum(float(r['pnl']) for r in old)
        direct=math.fsum(d for v,w,d in changed)
        yield dict(era=era,bp=bp,longs=len(entries),earlier=len(changed),
                   loss_to_profit=sum(v<0<w for v,w,d in changed),
                   profit_to_loss=sum(w<0<v for v,w,d in changed),
                   improved=sum(d>0 for v,w,d in changed),
                   worse=sum(d<0 for v,w,d in changed),
                   pnl_change_losers=sum(d for v,w,d in changed if v<0),
                   pnl_change_winners=sum(d for v,w,d in changed if v>0),
                   same_size_delta=direct,resizing_delta=net_diff-direct,total_delta=net_diff)


if __name__=='__main__':
    out=Path(sys.argv[1])
    save(out/'impact.csv',rounded(attribute(out)))
