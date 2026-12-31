"""QF61–66, QF69. Offline, frozen sizing and event times."""
from collections import defaultdict
from itertools import groupby
from pathlib import Path
import math, json, csv, sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'qf51'))
from shared import prior, allocate, evaluate, marks, CAP
from evidence import book_capacity


def assign(ts,mode):
    if mode=='G':
        return allocate(ts)
    if mode not in ('U','lot'):
        raise ValueError(mode)
    out = {}
    reserved = []
    for now,batch in groupby(sorted(ts,key=lambda t:t['start']),key=lambda t:t['start']):
        used = math.fsum(n for end,n in reserved if end>now)
        free = CAP-used if CAP-used>=1e-8 else 0.
        groups = defaultdict(list)
        for t in batch:
            groups[t['asset']].append(t)
        requests = {}
        for a,items in groups.items():
            raw = [t['sizes']['ewma'] for t in items]
            if not all(math.isfinite(x) and x>0 for x in raw):
                raise ValueError('bad size')
            requests[a] = max(raw) if mode=='lot' and a=='ALGO' else math.fsum(raw)
        scale = min(1.,free/math.fsum(requests.values()))
        for a,items in groups.items():
            base = math.fsum(t['sizes']['ewma'] for t in items)
            for t in items:
                k = t['arm'],now
                if k in out or t['end']<=now:
                    raise ValueError('duplicate or empty interval')
                out[k] = requests[a]*scale*t['sizes']['ewma']/base
                reserved.append((t['end'],out[k]))
    return out


def normalize(data,metric):
    target = min(data[k][metric] for k in ('U','G'))
    out = {}
    for k in ('U','G'):
        factor = target/data[k][metric]
        out[k] = dict(factor=factor,**{f:data[k][f]*factor for f in
                      ('net','stress_net','close_dd','worst_open','peak','sum_entries','hours_usdt')})
    return out


def detail(ts,mode):
    out = defaultdict(float)
    for t in ts:
        out[t['start']] += t['net']*t['sizes'][mode]/t['sizes']['original']
    return out


def books():
    result = []
    for file,digest in [(HERE.parent/'qf51/depth.json','63f21a5e5e5d742d60d7a7ca2148a8e82d3c1581975b6da955d97ee4ca48c143'),
                        (HERE/'ts81_books.json','c304ebf46ee254fbde0e9a8a61332e9510b08b9979d73c0bebe31d6dc8a499b8')]:
        prior.check(file,digest)
        for r in json.loads(file.read_text()):
            name = r['spec']['ctValCcy']
            cap = CAP if name=='ALGO' else 100.
            for side in ('asks','bids'):
                q = book_capacity(r,side,cap)
                left = q['lots']
                spec = r['spec']
                lot = float(spec['lotSz'])*float(spec['ctVal'])*float(spec['ctMult'])
                top = float(r['book'][side][0][0])
                total = 0.
                for p,n,*_ in r['book'][side]:
                    take = min(left,int(float(n)/float(spec['lotSz'])))
                    total += take*lot*float(p)
                    left -= take
                    if not left:
                        break
                if left or not math.isclose(total,q['volume_usdt']):
                    raise ValueError('book replay mismatch')
                slip = abs(total/(q['lots']*lot*top)-1)*10000 if q['lots'] else None
                result.append(dict(asset=name,side=side,ms=int(r['book']['ts']),slip_bp=slip,**q))
    return result


def build():
    ts = list(prior.inputs())
    bars = prior.prices()
    prices = marks()
    modes = {}
    for mode in ('U','lot','G'):
        sizing = assign(ts,mode)
        for t in ts:
            t['sizes'][mode] = sizing[t['arm'],t['start']]
        d = evaluate(ts,bars,prices,mode)
        d['hours_usdt'] = math.fsum(t['sizes'][mode]*(t['end']-t['start'])/3600000 for t in ts)
        d['allocated'] = sum(n>0 for n in sizing.values())
        d['peak_stress_used'] = d['peak']*.055
        modes[mode] = d
    u,g = detail(ts,'U'),detail(ts,'G')
    changed = {t['start'] for t in ts if abs(t['sizes']['G']-t['sizes']['U'])>1e-8}
    delta = modes['G']['net']-modes['U']['net']
    rows = [dict(arm=t['arm'],start=t['start'],end=t['end'],
                 **{k:t['sizes'][k] for k in modes}) for t in ts]
    out = dict(modes=modes,equal_entries=normalize(modes,'sum_entries'),
               equal_time_weighted=normalize(modes,'hours_usdt'),
               net_delta=delta,lot_effect=modes['lot']['net']-modes['U']['net'],
               lock_effect=modes['G']['net']-modes['lot']['net'],
               by_changed_entry=[dict(ms=m,delta=g[m]-u[m],without=delta-(g[m]-u[m]))
                                 for m in sorted(changed)],books=books())
    return out,rows


if __name__=='__main__':
    data,rows = build()
    with (HERE/'allocations.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(data,indent=2,allow_nan=False))
