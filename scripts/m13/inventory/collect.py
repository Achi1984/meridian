"""Public GitHub data export for M13.04, read only. Never commit generated snapshots."""
import json, pathlib, tempfile, subprocess, sys
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
PAPER='btc-entry-quartile-forward btc-direction-forward btc-funding-carry whale-copy-forward wld-breakout-forward meridian-forward-mt meridian-forward meridian-forward-listing okx-demo-d2 btc-regime-hybrid btc-hybrid-short-exception wallet-paper btc-fear-forward btc-grid-paper btc-macd-ema200-forward xrp-confirmation-forward'.split()
TARGETS={p:('paper-dashboard-data',p+'.json') for p in PAPER}
TARGETS.update({'w':('v12-winners140','report.json'),'v12-reversal-board':('v12-reversal-board','Dashboard.md'),'v12-volume176':('v12-volume176','Dashboard.md')})
def collect(name):
    branch,file=TARGETS[name]
    url='https://raw.githubusercontent.com/Achi1984/meridian/'+branch+'/'+file
    with urlopen(url,timeout=45) as r:
        content=r.read().decode('utf-8')
    return name, content if file.endswith('.md') else json.loads(content)
if __name__=='__main__':
    dest=pathlib.Path(sys.argv[1]).resolve()
    if dest.exists():raise FileExistsError(dest)
    with tempfile.TemporaryDirectory() as d:
        path=pathlib.Path(d)/'tmp'
        path.mkdir()
        with ThreadPoolExecutor(4) as pool:
            for name,data in pool.map(collect,TARGETS):
                (path/(name+'.json')).write_text(json.dumps(data),encoding='utf-8')
        subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('inventory.py').resolve())],cwd=d,check=True)
        with dest.open('xb') as f:f.write((path.parent/'inventory.csv').read_bytes())
