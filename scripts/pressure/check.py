import csv,math,subprocess
from pathlib import Path
for file in ('results.csv','coverage.csv','effects.csv','matched.csv'):
    expected=subprocess.check_output(['git','show','HEAD:scripts/pressure/'+file],text=True)
    for i,(a,b) in enumerate(zip(csv.reader(expected.splitlines()),csv.reader(Path(file).read_text().splitlines()),strict=True)):
        for x,y in zip(a,b,strict=True):
            if x!=y:
                assert math.isclose(float(x),float(y),rel_tol=0,abs_tol=2e-8),(file,i,x,y)
print('Reproduced all tables')
