"""Reproduce the six #2355 joint runs without modifying earlier journals."""
from pathlib import Path
import tempfile,sys,hashlib,csv
from contextlib import chdir
from datetime import date,timedelta
DIR=Path(__file__).resolve().parent
N=DIR.parent/'neighbors'
sys.path.insert(0,str(N))
from study25 import inputs,verify,simulate,write

def run(root):
    root=root.resolve()
    for line in (N/'neighbor.sha256').read_text().splitlines():
        sha,name=line.split()
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha
    with tempfile.TemporaryDirectory() as work:
        (Path(work)/'jobs.csv').write_bytes((N/'jobs.csv').read_bytes())
        with chdir(work):
            groups,daily=inputs(root)
    with (N/'trials.csv').open() as f:
        baseline={(r['block'],int(r['bp'])):r for r in csv.DictReader(f) if r['name']=='joint'}
    cases=groups[60]+groups[90]
    signals={(s.coin,s.day):s for s in cases}
    split=date(2024,1,1)
    for block,subset in [('full',cases),('early',[s for s in cases if s.day+timedelta(days=5)<split]),
                         ('late',[s for s in cases if s.day>=split])]:
        for bp in (10,20):
            v,trades=simulate(subset,daily,bp,'plain')
            for k in ('n','net','dd_pct','worst','ex5','max_open','max_margin','over_plan','liquidations','day_halts'):
                if abs(v[k]-float(baseline[block,bp][k]))>1e-7: raise ValueError((block,bp,k))
            for t in trades: verify(t,signals[t['coin'],t['day']],bp)
            write(DIR/f'{block}{bp}.csv',trades)
            print(block,bp,len(trades),v['net'])
if __name__=='__main__': run(Path(sys.argv[1]))
