from acceleration import *
from datetime import date

MODES = ('base','age','start','old','new','five','cool','pull')


def scale(mode,age,btc):
    return .5 if (mode=='age' and age>=5) or (mode=='start' and age==1 and btc<=0) else 1.


def pullback(anchor,closes,btc):
    if len(closes)!=7 or not all(0<x<math.inf for x in [anchor,*closes]):
        raise ValueError('incomplete closes')
    return closes[-1]/anchor>btc and closes[-1]<max(closes)


def win(a,b,c,d):
    return b>a and b/a>d/c


def portfolio(d,inputs,choices,q):
    original,hot,phase,bear,_ = inputs
    age = list(ages([phase[t] for t in MON]))
    orders = {m:{} for m in MODES}
    rows = []
    for j,t in enumerate(MON):
        btc = d['BTC'][t-1][1]/d['BTC'][t-8][1]-1
        row = dict(day=str(DAYS[t]),age=age[j],btc7=btc)
        for label in ('old','new','five'):
            count,item = choices.get((t,label),(0,None))
            anchor = q.get((item[2],DAYS[t-8],24)) if item else None
            coin,why = decide(item,anchor)
            row.update({label+'_id':item[3] if item else None,label+'_pick':item[2] if item else None,
                        label+'_coin':coin if age[j] else None,label+'_n':count,
                        label+'_status':why if age[j] else None})
            if label=='new':
                row.update(score=item[0] if item else None,prior=item[5] if item else None,
                           anchor=anchor,cmc=item[4] if item else None,pull_ok=False)
                if coin!='BTC':
                    closes = [q[coin,DAYS[i],24] for i in range(t-7,t)]
                    row['pull_ok'] = pullback(anchor,closes,btc+1)
        for m in MODES:
            w = original[t].copy()
            if age[j] and m in ('old','new','five','cool','pull'):
                k = row[(m if m in ('old','five') else 'new')+'_coin']
                if (m=='cool' and (row['prior'] or 0)>0) or (m=='pull' and not row['pull_ok']):
                    k = 'BTC'
                w = {'BTC':1} if k=='BTC' else {'BTC':.5,k:.5}
            factor = (0 if bear[t] else .5 if hot[t] else 1.)*scale(m,age[j],btc)
            orders[m][t] = {k:v*factor for k,v in w.items() if factor}
        rows.append(row)
    return orders,rows


def diagnostic(d,q,leaders,rows):
    # This function is called only after every order and account curve has been frozen.
    for j,(t,r) in enumerate(zip(MON,rows)):
        r.update(next_bull=None,changed=None,winner=None,excess=None,already=None,later=None)
        if j+1==len(rows):
            continue
        r['next_bull'] = int(rows[j+1]['age']>0)
        k = r['new_coin']
        if not k or k=='BTC':
            continue
        def op(i):
            return d[k][i][0] if k in d else q[k,DAYS[i],0]
        a,b = op(t),op(t+7)
        c,z = d['BTC'][t][0],d['BTC'][t+7][0]
        r['changed'] = int(not j or r['new_id']!=rows[j-1]['new_id'] or rows[j-1]['new_status']!='eligible')
        r['winner'] = int(win(a,b,c,z))
        r['excess'] = b/a-z/c
        r['already'] = int(leaders[j]==r['new_id'])
        if j+4<len(rows):
            r['later'] = int(r['new_id'] in leaders[j+1:j+5])
    changed = [r for r in rows if r['changed']]
    early = [r for r in changed if not r['already'] and r['later'] is not None]
    starts = [r for r in rows if r['age']==1 and r['next_bull'] is not None]
    return dict(coverage=dict(Counter(r['new_status'] for r in rows if r['age'])),
                changes=len(changed),wins=sum(r['winner'] for r in changed),
                mean_excess=mean(r['excess'] for r in changed) if changed else None,
                already=sum(r['already'] for r in changed),early=len(early),
                later=sum(r['later'] for r in early),
                warned=Counter('continued' if r['next_bull'] else 'failed' for r in starts if r['btc7']<=0),
                clear=Counter('continued' if r['next_bull'] else 'failed' for r in starts if r['btc7']>0))


def main():
    d,inputs,choices,leaders,q = setup()
    orders,rows = portfolio(d,inputs,choices,q)
    ref = json.loads((ROOT/'ttf210/results.json').read_text())
    out,curves = {},{}
    for key,bp,lag,h in [('7bp_lag0',7,0,0),('21bp_lag0',21,0,0),('21bp_hour',21,0,1),('21bp_lag1',21,1,0)]:
        block = out[key] = {}
        for m in MODES:
            r,w,c = replay(d,orders[m],inputs[4],rows,q,bp,lag,h,False)
            if m in ('base','old'):
                match = ref[key]['base' if m=='base' else 'top']
                if any(r[k]!=match[k] for k in ('end','dd','years','cost')):
                    raise ValueError(('control',m,key,r))
            if bp==7:
                curves[m] = c
                for row,x in zip(rows,w,strict=True):
                    row[m+'_ret'] = x
                r['without_top3'] = round(concentration(w,3),2)
                r['without2024'] = round(c[-1]*c[DAYS.index(date(2023,12,31))-START]/c[DAYS.index(date(2024,12,31))-START],2)
                r['alts'] = sum(len(plan)>1 for plan in orders[m].values())
            block[m] = r
    out['diagnostic'] = diagnostic(d,q,leaders,rows)
    with open('weekly.csv','w') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    with open('daily.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['date',*MODES])
        for i,day in enumerate(DAYS[START:]):
            writer.writerow([day,*[round(curves[m][i],7) for m in MODES]])
    out['hashes'] = {name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in ('weekly.csv','daily.csv')}
    Path('results.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()
