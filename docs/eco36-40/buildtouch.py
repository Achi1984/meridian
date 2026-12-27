"""Reproduce the WLD #6 audit slice from the already archived day."""
import sys,json
from pathlib import Path
from timing40 import ROOT
from extract35 import process
from analysis35 import pinned
from independent35 import one
def build(folder,out):
    day='2026-12-16'
    s='WLD-USDT-SWAP'
    ref=1797439678217
    out.mkdir(exist_ok=True)
    job=process((folder,out,s,day,{ref}))
    assert any(g['file']==job['file'] and g['sha256']==job['sha256'] for g in pinned('manifest.json'))
    prices,ties=one((folder,s,day,{ref}))
    (out/'wld.json').write_text(json.dumps(dict(archive=job,top=prices,ties=ties),indent=2))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
