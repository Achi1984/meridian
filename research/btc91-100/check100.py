from oi100 import pair,read,Path,csv
from oi_ref import rising
pins=set(Path('pins100.txt').read_text().splitlines())
with open('signals.csv') as f:
    data=list(csv.DictReader(f))
for e in data:
    d=e['date']
    rows=read(d,'metrics',pins)
    x=pair(rows,d)
    expected=rising(rows,d)
    if x is None or expected!=(x[1]>x[0]) or int(expected)!=int(e['rising']):
        raise ValueError(d)
print(len(data),'independent OI checks passed')
