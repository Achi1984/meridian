"""Small public outputs, no full market-feed mirror."""
import csv
import json
from validate import Path,START,H,DAY,cascade,clock,signals
from datetime import datetime,timezone

def build():
    raw=json.loads(Path('hours.json').read_text())
    inputs=json.loads(Path('inputs.json').read_text())
    results=json.loads(Path('results.json').read_text())
    def utc(t):return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
    with open('hours.csv','w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['utc','parquet_sha256','events','same_bar','bursts'])
        for i in range(192):
            h,rows=raw[str(i)]
            assert h
            groups=signals([(t,rx,d) for t,e,rx,d in rows],START-DAY)
            writer.writerow([utc(START+i*H),h,len(rows),sum(clock(t,rx)!=None for t,e,rx,d in rows),
                             sum(bool(cascade(g)) for g in groups.values())])
    Path('archives.json').write_text(json.dumps(inputs['sources'],sort_keys=True,indent=2)+'\n')
    with open('trades.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('entry_utc exit_bar_utc direction status net double triple equity'.split())
        equity=150.
        for r in results['new']['path']:
            equity*=1+r['r']
            w.writerow([utc(r['t']),utc(r['exit']),r['d'],r['status'],r['r'],r['z'],2*r['z']-r['r'],equity])
    assert round(equity,4)==results['new']['summary'][5]
if __name__=='__main__':build()
