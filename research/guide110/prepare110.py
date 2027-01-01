"""Repack source110.py output without changing numeric precision."""
from pathlib import Path
import csv, json, sys

def build(paths):
    rows=[json.loads(line) for p in paths for line in Path(p).read_text().splitlines()]
    assert len(rows)==len(set((s,y) for s,y,*_ in rows))==60
    rows.sort()
    for i,name,columns,n in [
            (3,'features.csv','symbol start close level atr volume median back observed first next rate',1990),
            (4,'paths.csv','symbol start ts open high low close rate target',76*48)]:
        data=[item for row in rows for item in row[i]]
        assert len(data)==n
        with open(name,'w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(columns.split())
            w.writerows(data)
    Path('months.json').write_text(json.dumps({s+str(y):h for s,y,h,*_ in rows if h},sort_keys=True,indent=1)+'\n')

if __name__=='__main__':
    build(sys.argv[1:])
