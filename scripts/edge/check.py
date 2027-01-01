import csv,json,math,subprocess
from pathlib import Path
for file in ('results.csv','groups.csv','rotation.csv','audit.csv'):
    expected=subprocess.check_output(['git','show','HEAD:scripts/edge/'+file],text=True)
    for i,(a,b) in enumerate(zip(csv.reader(expected.splitlines()),csv.reader(Path(file).read_text().splitlines()),strict=True)):
        for x,y in zip(a,b,strict=True):
            if x!=y:
                assert math.isclose(float(x),float(y),rel_tol=0,abs_tol=2e-8),(file,i,x,y)
cases=json.loads(Path('cases.json').read_text())
paper=list(csv.DictReader(Path('paper.csv').read_text().splitlines()))
assert len(cases)==len(paper)==5
for c,p in zip(cases,paper,strict=True):
    assert (c['symbol'],c['at'])==(p['symbol'],int(p['at']))
    assert not c['missing'] and c['signal'] and c['funding_time']<c['at']
print('Reproduced all tables and matched five OKX timestamps')
