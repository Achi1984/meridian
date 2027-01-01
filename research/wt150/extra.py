"""WT121–125. Additional direct month starts, coverage only."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import json
import sys

parent = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(parent/'wt90'), str(parent/'wt120')]
from history import BAR, SHIFT, stamp, index, collect, f, _validate
from signals import cascade
from study120 import flags

DAY = 96*BAR
DATES = [stamp(2021,m) for m in range(1,13)] + [stamp(2026,12)]
FIELDS = ('symbol','day','sample','messages','bursts','oi_bars','oi_pairs','flow_pairs','eligible','primary')


def _klines(symbol, day):
    date = datetime.fromtimestamp(day/1000,timezone.utc).date()
    market = symbol+'USDT'
    url = f"{f.BASE.removesuffix('/monthly')}/daily/klines/{market}/15m/{market}-15m-{date}.zip"
    files, result = {}, {}
    try:
        for i,row in enumerate(f.rows(url,files)):
            result[index(day)+i] = _validate(row, day+i*BAR)
        if len(result)!=96:
            raise ValueError(f'{len(result)} bars instead of 96')
    except collect.ERRORS as exc:
        return {}, {}, (url, str(exc))
    return result, files, None


def _one(task):
    s, day = task
    _, liquidations, source, digest, failure = collect._sample(task)
    events = {k+SHIFT: v for k,v in liquidations.items()}
    bursts = {k: d for k,v in events.items() if (d:=cascade(v))}
    files, failed = {}, {}
    if digest:
        files[source] = digest
    else:
        failed[source] = failure
    bars, oi = {}, {}
    # k + 1 can be the first observation of the next UTC day.
    days = [day,day+DAY] if index(day)+95 in bursts else [day]
    for t in days:
        _, values, proofs, issue = f._daily((s,t))
        if issue:
            failed[issue[0]] = issue[1]
        else:
            oi.update({k+SHIFT:v for k,v in values.items()})
            files.update(proofs)
        if bursts:
            values, proofs, issue = _klines(s,t)
            if issue:
                failed[issue[0]] = issue[1]
            else:
                bars.update(values)
                files.update(proofs)
    paired = flow = eligible = primary = 0
    for k,d in bursts.items():
        has_oi = k in oi and k+1 in oi
        paired += has_oi
        if not (k in bars and k+1 in bars and bars[k][4]>0 and bars[k+1][4]>0):
            continue
        flow += 1
        if not has_oi:
            continue
        eligible += 1
        primary += all(flags(d,*bars[k][4:6],*bars[k+1][4:6],oi[k],oi[k+1]))
    date = str(datetime.fromtimestamp(day/1000,timezone.utc).date())
    observed = sum(i in oi for i in range(index(day),index(day)+96))
    counts = [sum(map(len,events.values())), len(bursts), observed, paired, flow, eligible,
              primary if eligible or not bursts else None]
    if not digest:
        counts = [None,None,observed,None,None,None,None]
    return [s,date,int(bool(digest)),*counts],files,failed


def run():
    rows, sources, failures = [], {}, {}
    tasks = [(s,t) for t in DATES for s in ('SOL','ALGO')]
    with ThreadPoolExecutor(8) as pool:
        for row, files, failed in pool.map(_one,tasks):
            rows.append(row)
            sources.update(files)
            failures.update(failed)
            print('EXTRA150',','.join(str(v) if v is not None else '' for v in row),flush=True)
    Path('extra_sources.json').write_text(json.dumps(dict(columns=FIELDS,rows=rows,
        sources=sources,failures=failures),sort_keys=True,indent=2)+'\n')
    return rows


if __name__=='__main__':
    run()
