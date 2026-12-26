"""M19.02/06. Offline linear contracts, signed cash flows in USDT."""
from datetime import datetime
from zoneinfo import ZoneInfo
from math import isfinite, fsum
import csv
VIENNA=ZoneInfo('Europe/Vienna')
LOCK=int(datetime(2027,1,1,tzinfo=VIENNA).timestamp()*1000)

def guard(*times):
    if datetime.now(VIENNA).year>=2027 or any(type(t)!=int or not 0<=t<LOCK for t in times):
        raise ValueError('locked or invalid timestamp')

def settle(side, qty, entry_ms, exit_ms, entry_px, exit_px, events, bps):
    guard(entry_ms,exit_ms)
    if any(type(x) not in (int,float) for x in (side,qty,entry_px,exit_px,bps)): raise ValueError("type")
    if side not in (-1,1) or exit_ms<=entry_ms or not all(isfinite(x) and x>0 for x in (qty,entry_px,exit_px)) or not isfinite(bps) or bps<0:
        raise ValueError('contract')
    seen=set()
    flows=[]
    for t,p,r in events:
        guard(t)
        if type(p) not in (int,float) or type(r) not in (int,float): raise ValueError("type")
        if t in seen or not isfinite(p) or p<=0 or not isfinite(r):
            raise ValueError('funding')
        seen.add(t)
        if entry_ms<t<=exit_ms:
            flows.append(-side*qty*p*r)
    gross=side*qty*(exit_px-entry_px)
    fees=qty*(entry_px+exit_px)*bps/10000
    funding=fsum(flows)
    net=fsum((gross,-fees,funding))
    if not all(map(isfinite,(gross,fees,net))):
        raise ValueError('overflow')
    return gross,fees,funding,net

def save(path,rows):
    guard()
    if not rows: raise ValueError('empty')
    with open(path,'w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def journal(path,rows):
    seen=set()
    for r in rows:
        guard(r['entry_ms'],r['exit_ms'])
        key=r['run'],r['trade_id']
        if key in seen or r['entry_ms']>=r['exit_ms'] or not abs(r['gross']+r['funding_received']-r['fees']-r['net'])<1e-8:
            raise ValueError('duplicate or inconsistent trade')
        seen.add(key)
    save(path,rows)
