import csv,hashlib
from datetime import date,timedelta
from pathlib import Path
assert hashlib.sha256(Path('frozen.csv').read_bytes()).hexdigest()=='dae937041453ca7219a4e8ea250586baa3c71659c014689cba46e53210f3fd31'
with open('btc.csv') as f:
    btc=dict(csv.reader(f))
with open('frozen.csv') as f,open('entries.csv','w') as out:
    reader=csv.reader(f)
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(next(reader)+['regime'])
    for row in reader:
        d=date.fromisoformat(row[0])
        assert d.weekday()==0 and d+timedelta(days=5)<date(2026,12,1)
        p,q=[float(btc[str(d-timedelta(days=i))]) for i in (1,31)]
        writer.writerow(row+['bull' if p>1.05*q else 'bear' if p<.95*q else 'flat'])
