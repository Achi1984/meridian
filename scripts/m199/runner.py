"""One scheduled paper observation. Pin this file, paper.py and feeds.py by commit."""
import sys,tempfile,json,time
from pathlib import Path
from paper import guard,clock,run,dashboard,NAMES,FEE,buy,price
MARK='\n<details><summary>Kontodaten · JSON</summary>\n\n```json\n'
END='\n```\n</details>\n'
def pack(st):
    return dashboard(st)+MARK+json.dumps(st,ensure_ascii=True,allow_nan=False,indent=2)+END
def unpack(text):
    if not text.endswith(END) or text.count(MARK)!=1:raise ValueError('bad envelope')
    st=json.loads(text.split(MARK)[1][:-len(END)])
    if pack(st)!=text:raise ValueError('inconsistent dashboard')
    return st
def accept():
    from feeds import snapshot
    s=snapshot()
    result=buy(s,1000.)
    if result is None:raise ValueError('insufficient asks')
    qty,avg=result
    bid=price(s['bids'],qty)
    if bid is None or s['quote_ms']<s['now']-10000:raise ValueError('insufficient bids/stale')
    print(dict(at=s['now'],qty=qty,ask=avg,bid=bid,age=s['now']-s['quote_ms'],spread_bp=s['spread_bps'],
               oi=max(s['oi']),signal=s['signal'],funding=len(s['funding'])))
def step(before,init=False):
    guard(clock())
    if not init and not before:raise ValueError('no implicit initialization')
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)
        f=folder/'state.json'
        if not init:f.write_text(json.dumps(unpack(before)))
        run(folder,init)
        return pack(json.loads(f.read_text()))
if __name__=='__main__':
    guard(clock())
    if sys.argv[1:]==['--accept']:accept()
    else:
        dest=Path('ALGO.md')
        initial=sys.argv[1:]==['--init']
        if initial and dest.exists():raise ValueError('no reset')
        old='' if initial else dest.read_text()
        new=step(old,initial)
        guard(clock())
        dest.with_suffix('.tmp').write_text(new)
        dest.with_suffix('.tmp').replace(dest)
