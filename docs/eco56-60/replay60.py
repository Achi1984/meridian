"""Fixed operating comparisons only. No signal search, execution, or parameter choice."""
from slices60 import ROOT,LAG,HOLD,gzip,sha,check,pinned,receive52,json
from decimal import Decimal as D
from verify35 import read
FEE=D('0.0007')
UNIT=10
L=ROOT/'l260'

def midpoint(book):
    bid,ask=max(book['bids']),min(book['asks'])
    check(0<bid<ask)
    return (bid+ask)/2

def size(asks,cap):
    check(0<cap<=1000)
    cost=D(0)
    lots=0
    for px,available in sorted(asks.items()):
        check(px>0 and available>0 and int(available)==available)
        unit=px*UNIT*(1+FEE)
        take=min(int(available),int((cap-cost)//unit))
        lots+=take
        cost+=unit*take
        if take<available:break
    else:raise ValueError('depth insufficient to certify maximum')
    check(lots>0 and cost<=cap)
    return lots,cost

def execute(levels,lots,buy):
    check(type(lots)==int and lots>0)
    total=D(0)
    fills=[]
    for px in sorted(levels,reverse=not buy):
        take=min(lots,levels[px])
        check(px>0 and take>0 and take==int(take))
        total+=px*take*UNIT
        fills.append([px,take])
        lots-=take
        if not lots:return total,fills
    raise ValueError('insufficient depth')

def walk(t0,segment,cap=None):
    """Freeze size on the first boundary, before applying any message at T or later."""
    p=L/f'{t0}.gz'
    check(sha(p)==segment['sha'])
    book={'asks':{},'bids':{}}
    pre=arr=None
    last=0
    with gzip.open(p) as stream:
        for i,line in enumerate(stream):
            row=json.loads(line)
            t=int(row['ts'])
            check(row['instId']=='ALGO-USDT-SWAP' and t>=last)
            if t>=t0 and pre is None:
                check(0<last<t0)
                midpoint(book)
                pre=last
                if cap is not None:lots,cost=size(book['asks'],cap)
            if t>t0+LAG and arr is None:arr=t
            if arr and t>arr:
                check(arr==segment['end'] and t==segment['follow'] and not stream.read(1))
                break
            if row['action']=='snapshot':book={'asks':{},'bids':{}}
            else:check(i and row['action']=='update')
            for side,levels in book.items():
                for x,y,_ in row[side]:
                    px,q=D(x),D(y)
                    check(px>0 and q>=0 and int(q)==q)
                    if q:levels[px]=int(q)
                    else:levels.pop(px,None)
            last=t
        else:raise ValueError('no closing timestamp')
    mid=midpoint(book)
    if cap is None:return arr,book['bids'],mid
    return pre,lots,cost,arr,book['asks'],mid

def funding(a,b,lots,rates,marks):
    check(min(rates)<=a<b<max(rates)+28800000)
    times=[t for t in sorted(rates) if a<t<=b]
    return sum((rates[t]*marks[t]*lots*UNIT for t in times),D(0)),times

def run():
    manifest=json.loads(read(L/'manifest.json','43a601fa9b65a771fc0bc76ccfe6ba2e58e28648f8b5b9cde8786d682df7cf30'))
    spec=pinned('ALGO-spec.json')['data'][0]
    check(spec['instId']=='ALGO-USDT-SWAP' and spec['ctValCcy']=='ALGO' and spec['ctType']=='linear')
    check(D(spec['ctVal'])==UNIT and spec['lotSz']==spec['ctMult']=='1')
    inputs=receive52.run()['rows']
    prev=json.loads((ROOT/'proof/prev52.json').read_text())
    rates={int(x['fundingTime']):D(x['realizedRate']) for x in receive52.load('fund40/ALGO-rates.json','24132855e3cd4ab78160c42b0fd678577a8927dc47fdd0d9d831dfa9a9eb5929')}
    check(sorted(rates)==list(range(min(rates),max(rates)+1,28800000)))
    marks={x['t']:D(x['row'][1]) for x in receive52.load('fund40/marks.json','adb27126f29eb4ca6bdbf862cacce4d9700f31a4c5ecf715d5003f9338859a34') if x['kind']=='mark' and x['symbol']=='ALGO' and x['row'][-1]=='1'}
    rows=[]
    for r in sorted(inputs,key=lambda x:x['n']):
        state=json.loads(next(x['state'] for x in prev if x['run']==r['run']),parse_float=D)
        cap=min(D(1000),state['cash'])
        t=r['inputs_by']
        x=r['at']+HOLD
        pre,lots,planned,a,asks,m1=walk(t,manifest.pop(str(t)),cap)
        check(D(spec['minSz'])<=lots<=D(spec['maxMktSz']))
        buy,enter=execute(asks,lots,True)
        b,bids,m2=walk(x,manifest.pop(str(x)))
        sell,leave=execute(bids,lots,False)
        check(pre<t<t+LAG<a<x<x+LAG<b)
        paid,times=funding(a,b,lots,rates,marks)
        fee=(buy+sell)*FEE
        impact=buy-sell+(m2-m1)*UNIT*lots
        check(impact>=0)
        net=sell-buy-fee-paid
        rows.append(dict(n=r['n'],lots=lots,pre_ts=pre,entry_ts=a,exit_ts=b,buy=buy,sell=sell,
            fees=fee,funding=paid,net=net,stress=net-fee-impact-max(0,paid),over=buy*(1+FEE)>cap,
            start=r['at'],reference=t,cap=cap,planned=planned,debit=buy*(1+FEE),times=times,
            entry_impact=buy-m1*UNIT*lots,impact=impact,enter=enter,leave=leave,actual=None))
    check(not manifest and len(rows)==4)
    return rows
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
