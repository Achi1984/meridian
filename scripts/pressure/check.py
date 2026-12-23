import csv,math,subprocess
from pathlib import Path
for file in ('results.csv','coverage.csv','effects.csv','matched.csv'):
    expected=subprocess.check_output(['git','show','HEAD:scripts/pressure/'+file],text=True)
    for i,(a,b) in enumerate(zip(csv.reader(expected.splitlines()),csv.reader(Path(file).read_text().splitlines()),strict=True)):
        for x,y in zip(a,b,strict=True):
            if x!=y:
                assert math.isclose(float(x),float(y),rel_tol=0,abs_tol=2e-8),(file,i,x,y)
print('Reproduced all tables')

# Compare every published 96-hour table cell with the generated account output.
with open('results.csv') as f:
    rows={(r['block'],r['mode']):r for r in csv.DictReader(f) if r['h']=='96'}
table=[s.split('|')[1:-1] for s in Path('README.md').read_text().splitlines() if s.startswith('|')][2:]
labels=['Bisherige Regel verlängert','Bisherige nur bei ETH-Stärke','Long','Short','Beide Richtungen','Gegen ETH','Gegen BTC']
modes=['reference','eth_strong','long','short','switch','pair_eth','pair_btc']
for label,mode,line in zip(labels,modes,table,strict=True):
    early,late=rows['early',mode],rows['late',mode]
    values=[early['net'],late['net'],late['dd'],late['double'],late['ex5'],early['combined'],late['combined']]
    assert line==[label]+[f'{float(v):.2f}'.replace('.',',').replace('-','−') for v in values],label
print('Verified all 49 README figures')
