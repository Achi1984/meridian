from timing import need,tick,wld,algo
from pathlib import Path
import json,hashlib,csv
from decimal import Decimal as D
from datetime import datetime
root=Path(__file__).resolve().parents[1]
def read(name):return json.loads((root/name).read_bytes(),parse_float=D)
def near(a,b):need(abs(a-b)<D('1e-7'),'account difference')
def blob(path,h):
    b=(root/path).read_bytes()
    need(hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==h,'Git blob')
def inventory():
    hashes=read('raw115/blobs.json')
    blob('raw115/wld.json',hashes.pop('wld'))
    blob('raw115/wld_source.txt','dc7195e5e513ef2ca525d304f98345b4175ca1dd')
    prior=read('raw105/report.json')['accounts']
    need(len(prior)==len(hashes)==25 and {r['branch'] for r in prior}==set(hashes),'inventory')
    results=[]
    for r in prior:
        b=r['branch']
        file='raw115/acct/'+b+'.json'
        s=read(file)
        if b.startswith('mr-paper-'):
            need(s['paper'] and s['closed']==[] and s['bot'].lower()==b.split('-')[-1],'mr')
            t=s['last']*1000
            net=0
            for p in s['positions'].values():
                tick(p['updated']*1000)
                near(p['side']*(p['mark']-p['entry'])*p['qty']-p['cost']+p['funding'],p['net'])
                net+=p['net']
            realized=closed=0
            opened=len(s['positions'])
        else:
            blob(file,hashes[b])
            need(s['live'] is False and s['version']==r['version'] and s['start']==r['start_ms'],'identity')
            t=s['observed_until']
            need(not s.get('position') and not s.get('positions'),'new position')
            opened=0
            closed=s['closed']
            realized=net=s['net']
        tick(t)
        need(t>=r['observed_ms'] and closed==r['closed'] and s['initial']==r['initial_usdt'],'snapshot')
        near(s['equity']-s['initial'],net)
        near(realized,r['realized_net_usdt'])
        results.append(dict(bot=b,asof=t,advanced=t>r['observed_ms'],closed=closed,opened=opened,
                            realized=realized,marked=net,capital=s['initial'],approved=False))
    return results
def demo():
    d=read('raw115/demo.json')
    rows=d['trades']
    need(d['demo'] and d['currency']=='USD' and len(rows)==17 and all(x['demo'] and x['fees']==0 and x['closedAt']<'2026-12-29' for x in rows),'demo')
    total=sum(x['realizedPnl'] for x in rows)
    near(d['balance']-100000,total)
    out={}
    for sym in ['XAU/USD','XAU/USDT']:
        tr=[x for x in rows if x['symbol']==sym]
        need(len(set((x['openedAt'],x['entryPrice']) for x in tr))==1,'gold entry')
        gross=turn=0
        for x in tr:
            need(x['side']=='short','direction')
            diff=x['quantity']*(x['entryPrice']-x['exitPrice'])
            near(diff,x['realizedPnl'])
            gross+=diff
            turn+=x['quantity']*(x['entryPrice']+x['exitPrice'])
        out[sym]=dict(legs=len(tr),gross=gross,after14=gross-turn*D('.0014'),actual_financing=None)
    return dict(pnl=total,unallocated=d['balance']-100000-total,gold=out)
def run():
    need(hashlib.sha256((root/'raw105/freeze-183/freeze.json').read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde','freeze')
    accounts=inventory()
    return dict(accounts=accounts,totals={k:sum(r[k] for r in accounts) for k in ['closed','opened','advanced','realized','marked']},
        demo=demo(),algo=algo(read('clock56.json'),read('receive52.json')['rows']),
        wld=wld(read('raw115/wld.json'),read('events40.json')['wld']),approval=False)
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
