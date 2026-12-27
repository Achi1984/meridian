"""Operational sensitivity on fixed events, never orders or predictions."""
from extract50 import BASE,events,check,DELAYS,sys,json
from decimal import Decimal as D
sys.path.extend(str(BASE/f'end{n}') for n in (40,45))
from matrix45 import after_book,load,take
from funding39 import run as funding
from check40 import net

def price(asset,r,ref,segment):
    book,t=after_book(ref,asset,dict(segment,file=str(BASE/'l250'/segment['file'])))
    mid=(max(book['bids'])+min(book['asks']))/2
    sign=r['direction']
    base=D(r['base'])
    buy=sign==1
    value,levels=take(book['asks' if buy else 'bids'],buy,r['lots'],base/r['lots'])
    impact=sign*(value-mid*base)
    check(impact>=0 and t>ref)
    return dict(symbol=asset,leg=r['leg'],direction=sign,ts=t,gap=t-ref,value=value,
                impact=impact,levels=levels,fee=value*(7 if asset=='ALGO' else 8)/10000)
def clean(r):
    return {**r,**{k:D(r[k]) for k in ('value','fee','impact')}}
def paid(times,a,b,base,side,rates,marks):
    check(min(rates)<=a<b<max(rates)+28800000)
    check([t for t in sorted(rates) if a<t<=b]==times)
    return sum((side*base*rates[t]*marks[t] for t in times),D(0))
def verify(results,other):
    pending={(int(n),int(d)):v for n,row in other.items() for d,v in row.items()}
    check(len(pending)==44 and set(results['WLD'])==set(DELAYS))
    for delay,report in results['WLD'].items():
        check(len(report['rows'])==18)
        for row in report['rows']:
            if not row['books']:continue
            book,=row['books']
            proof=pending.pop((row['n'],delay))
            check(proof['ts']==book['ts'] and D(proof['value'])==book['value'])
    check(not pending)

def run():
    data=events()
    seg=load(BASE/'l250/manifest.json','366d33030a877766c4da7a8b51bba29c4609ca89f3f316444fb3ffd75cc57e2d')
    old=load(BASE/'diagnostics35.json','a4bdd7e4f1444949c32dc2593f087034ecc560743d6de752bf12471adfae87b9')
    prior=load(BASE/'findings40.json','1fd6c5d43f1a0da41325bd78da336d683281c1bab1b153520023bd2bcb36f0f1')
    fund=funding()
    results={}
    for asset,book in [('ALGO','ALGO240'),('WLD','WLD')]:
        rates={int(x['fundingTime']):D(x['realizedRate']) for x in json.loads((BASE/f'fund40/{asset}-rates.json').read_text())}
        marks={x['t']:D(x['row'][1]) for x in json.loads((BASE/'fund40/marks.json').read_text()) if x['kind']=='mark' and x['symbol']==asset}
        algo=asset=='ALGO'
        legs={(r['n'],r['leg']):clean(r) for r in old['legs'] if r['symbol']==asset}
        records=data[asset.lower()]
        results[asset]={}
        for delay in DELAYS:
            rows=[]
            for f in fund[book]['rows']:
                n=f['n']
                pair=[legs[n,k] for k in ('entry','exit')]
                check(pair[0]['base']==pair[1]['base'] and pair[0]['direction']==-pair[1]['direction'])
                baseline=net(pair,f['mark_reference_lots'])
                oldrow=prior['books'][book]['rows'][n-1]
                check(n==oldrow['n'] and baseline==(D(oldrow['proxy']),D(oldrow['stress'])))
                event=next(e for e in records if e['n']==n)
                changed=[]
                flag=False
                for i,r in enumerate(pair):
                    if algo:
                        at=next(x['at'] for x in records if x['n']==n and x['leg']==r['leg'])
                    elif i and event['stop']:
                        at=event['stop']
                        check(event['signal']<at)
                        flag=at<event['received']
                    else:continue
                    ref=at+delay
                    new=price(asset,r,ref,seg.pop(str(ref)))
                    pair[i]=new
                    changed.append(new)
                if algo:a,b=[x['ts'] for x in pair]
                else:a,b=event['signal'],pair[1].get('ts',event['exit_received'])
                if changed:
                    charge=paid(f['model_times' if algo else 'reference_times'],a,b,D(legs[n,'entry']['base']),pair[0]['direction'],rates,marks)
                else:charge=f['mark_reference_lots']
                val,stress=net(pair,charge)
                rows.append(dict(n=n,proxy=val,stress=stress,delta=val-baseline[0],
                                 fees=sum(x['fee'] for x in pair),funding=charge,
                                 early_touch=flag,books=changed,actual=None))
            res={k:sum(r[k] for r in rows) for k in ('proxy','stress','fees','funding','delta')}
            res['delta_other']=sum(r['delta'] for r in rows if not r['early_touch'])
            res['max_gap_ms']=max(x['gap'] for r in rows for x in r['books'])
            results[asset][delay]=dict(**res,rows=rows)
    check(not seg)
    verify(results,load(BASE/'verify48.json','7f9a3ac950aa46f7ee8b80e33668ff9800330a5d945bc5b7c97797952fadd1bc'))
    return results
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
