from exit_slices import exits
from book import D,read,exact,need,replay,root,ProcessPoolExecutor,json
from statistics import median
import csv,sys
def funding(sym,side,qty,start,end):
    need(start<end,'nonpositive interval')
    interval=28800000
    rates=read('old/fund40/'+sym+'-rates.json')
    rate={int(x['fundingTime']):D(x['realizedRate']) for x in rates if x['instId']==sym+'-USDT-SWAP'}
    need(len(rates)==len(rate),'rate count')
    marks={x['t']:D(x['row'][1]) for x in read('fund40/marks.json') if x['symbol']==sym and x['kind']=='mark' and x['row'][-1]=='1' and int(x['row'][0])==x['t']}
    times=list(range((start//interval+1)*interval,end+1,interval))
    need(all(t in rate and t in marks for t in times),'missing settlement')
    return sum((side*qty*marks[t]*rate[t] for t in times),D(0)),len(times)
def validate_entries(rows):
    checks=exact('independent125/result.json')
    need(len(checks)==30 and {(r['n'],r['tag']) for r in checks}=={(i,k) for i in range(1,19) if i not in (5,6,16) for k in ('early','late')},'independent coverage')
    for r in checks:
        y=rows['WLD',r['n']]
        q=y[r['tag']]
        need(y['lots']==r['lots'] and q['book']==r['book'] and D(q['price'])==D(r['price']) and D(q['with_fee'])==D(r['with_fee']),'entry')
def run():
    rows={(r['symbol'],r['n']):r for r in read('results120.json')}
    validate_entries(rows)
    refs={(r['symbol'],r['n']):r for r in read('reviewer125/result.json')}
    need(len(rows)==22 and set(refs)==set(rows),'scope')
    times=list(exits())
    need(len(times)==22,'exits')
    jobs=[]
    for (s,n),r in rows.items():
        symbol,t=times[n-1+(4 if s=='WLD' else 0)]
        need(symbol==s,'instrument')
        jobs.append((s,t,-r['side'],r['lots']))
    with ProcessPoolExecutor(max_workers=4) as pool:
        out=list(pool.map(replay,jobs))
    results=[]
    for ((sym,n),r),z in zip(rows.items(),out):
        ref=refs[sym,n]
        need(z['book']==ref['book'] and z['nominal']==D(ref['nominal']),'exit')
        x=r['late']
        why=[]
        if x['book']>=z['book']:why.append('time')
        if not x['within_nominal']:why.append('nominal')
        elif not x['within_with_fee']:why.append('fee')
        if r.get('late_beyond'):why.append('stop')
        entry=D(x['nominal'])
        fees=D(x['fee'])+z['fee']
        row=dict(symbol=sym,n=n,entry_ms=x['book'],exit_ms=z['book'],entry=entry,exit=z['nominal'],fees=fees,flags=why,net=None)
        if 'time' not in why:
            qty=r['lots']*(10 if sym=='ALGO' else 1)
            paid,count=funding(sym,r['side'],qty,x['book'],z['book'])
            gross=r['side']*(z['nominal']-entry)
            row.update(settlements=count,funding=paid,gross=gross,diagnostic=gross-fees-paid,net=None if why else gross-fees-paid,nominal_hours=entry*(z['book']-x['book'])/3600000)
        results.append(row)
    return results
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
