"""M19.156–159. Frozen bar-based PbD proxy applied to M19.153."""
import sys
import json
from pathlib import Path
from history import guard,M
from study155 import (prepare,decision,replay,PERIODS,MODES,write,qualifies,
                      summarize,top5,weekly,simulate)
from transfer120 import START,END,STEP


def snapshot(bars,d):
    from profile160 import shape,profile
    guard(d)
    if d%STEP or not START+96*STEP<=d<=END:
        raise ValueError('decision boundary')
    i=(d-START)//STEP
    window=bars[i-96:i]
    if [r['time'] for r in window]!=list(range(d-96*STEP,d,STEP)):
        raise ValueError('history')
    label=shape(window[-16:])
    price=window[-1]['close']
    result=dict(shape=label,close=price)
    for name,typical in [('spread',False),('hlc3',True)]:
        poc,lo,hi,_=profile(window,typical)
        result.update({name:label=='P' and price>poc,name+'_poc':poc,
                       name+'_val':lo,name+'_vah':hi})
    return result


def panels(root,audit):
    events,out={},[]
    for coin in sorted({r['coin'] for r in audit}):
        folder='m193' if coin in ('ALGO','ETH') else 'm195transfer'
        bars=json.loads((root/folder/f'{coin}.json').read_bytes())['bars']
        guard(bars[-1]['time']+STEP)
        for r in audit:
            if r['coin']!=coin:
                continue
            entry=r['entry']
            k,f=decision(r['phase'],r['first'],r['strong'],r['half'],153)
            for minutes in sorted({m for m in (k,r['first']) if m}):
                d=entry+(minutes-5)*M
                info=snapshot(bars,d)
                events[coin,entry,minutes]=info
                out.append(dict(coin=coin,entry=entry,phase=r['phase'],decision=d,
                    first=minutes==r['first'],strong=r['strong'] if minutes==r['first'] else None,
                    fraction=f if minutes==k else 0.,**info))
    return events,out


def diagnose(rows,phase,decisions,prices,events):
    _,audit=simulate(rows,[],phase,14,'adaptive')
    out=[]
    for a in audit:
        t=a['entry']
        label,k,strong,_=decisions['ALGO',t]
        if not k:
            continue
        info=events['ALGO',t,k]
        end,ret=prices['ALGO',t,14,1.]
        if not t+(k-5)*M<end<a['exit']:
            raise ValueError('chronology')
        out.append(dict(entry=t,k=k,phase=label,strong=strong,**info,
                   early_minus_hold=ret*a['notional']-a['pnl']))
    return out


def run(root):
    guard(END)
    groups,shorts,phase,decisions,prices,audit=prepare(root)
    events,detail=panels(root,audit)
    write('profiles160.csv',detail)
    write('oi160.csv',diagnose(groups['ALGO'],phase,decisions,prices,events))
    scores,gates=[],[]
    for coin,rows in groups.items():
        for mode in MODES if coin=='ALGO' else ('adaptive',):
            for period,start,stop in PERIODS:
                left,right=([r for r in stream if start<=r[0]<stop] for stream in (rows,shorts))
                for bp in (7,14):
                    controls={}
                    for rule in ('base','153','spread','hlc3'):
                        changes={}
                        veto=set()
                        for entry,*_ in left:
                            k,f=decision(*decisions[coin,entry],153)
                            if f and rule!='base':
                                if rule!='153' and events[coin,entry,k][rule]:
                                    veto.add(entry)
                                    continue
                                end,ret=prices[coin,entry,bp,f]
                                changes[entry]=(end,ret,f)
                        trades,orders=replay(left,right,changes,bp,mode,coin)
                        if rule in ('base','153'):
                            controls[rule]=trades
                        refs=[controls['base'],controls.get('153',controls['base'])]
                        stats=[]
                        for ref in refs:
                            omit=top5(weekly(ref))
                            s=summarize(trades,omit)
                            stats.append((s,qualifies(s,summarize(ref,omit))))
                        s=stats[0][0]
                        scores.append(dict(coin=coin,mode=mode,period=period,bp=bp,rule=rule,
                            n=len(orders),veto=sum(('long',t) in orders for t in veto),
                            net=s['total'],dd_pct=s['dd_pct'],ex5=s['own'],ex_base5=s['common'],
                            ex_153_5=stats[1][0]['common'],pass_base=stats[0][1],
                            pass_153=stats[1][1] if rule in ('spread','hlc3') else None))
            for rule in ('spread','hlc3'):
                checks=[r for r in scores if r['coin']==coin and r['mode']==mode and
                        r['period'] in ('2024-26','2024-25','2026') and r['rule']==rule]
                if len(checks)!=6:
                    raise ValueError('gate')
                gates.append(dict(coin=coin,mode=mode,rule=rule,
                    vs_base=sum(r['pass_base'] for r in checks),vs_153=sum(r['pass_153'] for r in checks),
                    accepted=all(r['pass_base'] and r['pass_153'] for r in checks)))
    write('scores160.csv',scores)
    write('gates160.csv',gates)


if __name__=='__main__':
    run(Path(sys.argv[1]))
