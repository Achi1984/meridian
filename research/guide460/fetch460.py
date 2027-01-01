"""Public ALGO entry minutes only."""
import csv,sys,json
from pathlib import Path
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'guide260'))
from fetch260 import fetch

def collect(y):
    with open(root/'guide260/entries.csv') as f:
        wanted={int(r['start']) for r in csv.DictReader(f) if r['name'] in ('A120','A240')
                and datetime.fromtimestamp(int(r['start']),timezone.utc).year==y}
    out,pins={},{}
    for month in range(1,12):
        path=f'monthly/klines/ALGOUSDT/1m/ALGOUSDT-1m-{y}-{month:02}'
        data,pins[path]=fetch(path)
        for row in csv.reader(data):
            if row[0].isdigit() and (t:=int(row[0])//1000) in wanted:
                o,h,l,c,v=map(float,row[1:6])
                assert 0<l<=min(o,c)<=max(o,c)<=h and v>0 and t not in out
                out[t]=(o,h,l,v)
    assert set(out)==wanted and wanted
    return out,pins

if __name__=='__main__':
    print(json.dumps(collect(int(sys.argv[1]))))
