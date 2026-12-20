"""LS15–25. Development data only. No account or order interfaces."""
from pathlib import Path
import json
import math
from statistics import fmean, median

import allocation
import desk
import flow
import maker
import pairs
from attribution import permits
from challengers import falling
from sweep import BAR, DAY, _signals, run


def hurst(window):
    """Slope of log mean rescaled range on log block length, on log returns."""
    if len(window) != 257:
        return None
    r = [math.log(b['close']/a['close']) for a,b in zip(window, window[1:])]
    values = []
    for n in (8,16,32,64):
        ratios = []
        for j in range(0,len(r),n):
            block = r[j:j+n]
            avg = fmean(block)
            path = [0.]
            for x in block:
                path.append(path[-1]+x-avg)
            sd = math.sqrt(fmean((x-avg)**2 for x in block))
            if sd > 0:
                ratios.append((max(path)-min(path))/sd)
        if not ratios:
            return None
        values.append(math.log2(fmean(ratios)))
    return sum((i-1.5)*v for i,v in enumerate(values))/5


def parkinson(window):
    return math.sqrt(fmean(math.log(b['high']/b['low'])**2 for b in window)/(4*math.log(2)))


def candidates(bars,costs):
    mask = falling(bars,permits(bars,costs))
    out = {}
    for i,(b,s) in enumerate(zip(bars[:-1],_signals(bars,'LS02'))):
        if s and mask.get(b['time']):
            side, extreme = s
            tick = costs['tick']
            out[b['time']+BAR] = (i,side,maker._limit(b['close'],tick,side),extreme-side*tick)
    return out


def filters(bars,i,at,tape):
    row = tape.get(str(at))
    valid = (flow._valid(row,at) and
             math.isclose(row.get('contracts',-1),bars[i]['volume'],abs_tol=1e-6))
    v = row['vpin'] <= .30 if valid else None
    e = row['entropy'] >= .90 if valid else None
    h = hurst(bars[max(0,i-256):i+1])
    sigma = parkinson(bars[i-13:i+1])
    recent = flow.amihud(bars[i-4:i+1])
    prior = [flow.amihud(bars[j-4:j+1]) for j in range(i-4,i-97,-4)] if i>=100 else []
    limit = 2*median(prior) if prior and None not in prior else None
    checks = dict(LS15=v,LS16=e,LS17=v and e,LS18=h is not None and h<.45,
                  LS19=True,LS20=recent<=limit if recent is not None and limit is not None else None)
    if i<100:
        checks['LS20'] = False
    return dict(checks=checks,hurst=h,sigma=sigma,amihud=recent,limit=limit,
                flow_verified=valid)


def book_tests(bars,costs,orders,books,features,factor):
    for name in ['LS11-ref','LS15','LS16','LS17','LS18','LS19','LS20']:
        selected, missing = {}, []
        for at,(_,side,entry,stop) in orders.items():
            f = features[at]
            ok = f['checks'].get(name,True)
            if ok is None:
                missing.append(at)
            elif ok:
                if name=='LS19':
                    tick = costs['tick']
                    pad = math.ceil(.5*entry*f['sigma']/tick)*tick
                    stop = round(stop-side*pad,8)
                selected[at] = side,entry,stop
        r = desk.replay(bars,costs,selected,books,factor,False)
        r.update(variant=name,missing_features=missing,
                 filtered=len(orders)-len(selected)-len(missing))
        if missing or r['status']!='ok':
            r['status'] = 'blocked'
        yield name,r


def portfolio(bars,costs,factor,timed):
    # Reuse the frozen engine. Each prefix includes open PnL at liquidation.
    curves = {'LS21': timed['daily']}
    mask = permits(bars,costs)
    execution = dict(costs,fee_bps=5*factor,slip_bps=2*factor)
    for name,votes in [('LS07',mask),('LS08',falling(bars,mask))]:
        prior = 1000.
        curves[name] = []
        for end in range(96,len(bars)+1,96):
            value = run(bars[:end],'LS06',execution,votes)['equity']
            curves[name].append(value/prior-1)
            prior = value
    return allocation.allocate(curves)


def reconcile(rows,orders,bars):
    accepted = {}
    for at,(i,*_) in orders.items():
        row = rows.get(str(at))
        if flow._valid(row,at) and math.isclose(row['contracts'],bars[i]['volume'],abs_tol=1e-6):
            accepted[str(at)] = row
    return accepted


def study(bars,costs,books,eth,out,report,records,journal,digest):
    orders = candidates(bars,costs)
    path = out/'flow.json'
    prior = json.loads(path.read_text()) if path.exists() else {}
    seed = Path(__file__).with_name('flow_evidence.json')
    if seed.exists():
        prior.update(json.loads(seed.read_text())['results'])
    tape = reconcile(flow.refresh(list(orders),reconcile(prior,orders,bars)),orders,bars)
    path.write_text(json.dumps(tape,allow_nan=False))
    features = {at:filters(bars,x[0],at,tape) for at,x in orders.items()}
    indexed = {b['at']:b for b in books}
    if len(indexed)!=len(books):
        raise ValueError('duplicate L2')
    records['features'] = features
    summary = report['quant'] = dict(total=len(orders),verified=sum(
        f['flow_verified'] for f in features.values()),errors={})
    source = digest([bars,costs,books,tape,eth])
    for factor,phase in [(1,'quant'),(2,'quant_stress')]:
        results = dict(book_tests(bars,costs,orders,indexed,features,factor))
        try:
            results.update(pairs.run(bars,eth[0] if eth else None,costs,
                                            eth[1] if eth else None,factor=factor))
        except ValueError as exc:
            summary['errors']['LS22'] = str(exc)[:70]
            results.update(pairs.run(bars,None,costs,None,factor))
        results.update(portfolio(bars,costs,factor,results['LS21']))
        ref = results['LS11-ref']
        if ref['status']=='ok':
            for name in ('LS15','LS16','LS17','LS18','LS20'):
                result = results[name]
                if result['status']=='ok':
                    ignored = [trade for trade in ref['trades']
                               if not features[trade['entry_time']]['checks'][name]]
                    result['comparison'] = dict(
                        skipped_closed=len(ignored),skipped_net=sum(t['net'] for t in ignored),
                        equity_delta=result['equity']-ref['equity'])
        for name in ['LS11-ref']+['LS'+str(n) for n in range(15,26)]+['Equal']:
            r = results.get(name)
            row = dict(variant=name,phase=phase,trades=None,net=None,drawdown=None)
            if r is None:
                status = 'ETH fehlt'
            elif r.get('status','ok')!='ok':
                status = 'Messdaten fehlen' if r.get('missing_features') else 'L2 fehlt'
            else:
                status = 'Entwicklung'
                if 'trades' in r:
                    row['trades'] = len(r['trades'])
                    if 'filtered' in r:
                        status += ' · '+str(r['filtered'])+' gefiltert'
                else:
                    status = 'Tageswerte · explorativ'
                if row['trades']==0 and not r.get('open'):
                    status = 'Keine Trades'
                else:
                    row.update(net=r['equity']-1000,drawdown=r['drawdown'])
            row['status'] = status
            records[phase+'-'+name] = r
            report['rows'].append(row)
            journal.append(dict(phase=phase,variant=name,data=source,
                                start=bars[0]['time'],end=bars[-1]['time']+BAR,
                                factor=factor,outcome=row.copy()))
    print('LS15-25',summary,[(r['variant'],r['net'],r['trades']) for r in report['rows']
                              if r['phase']=='quant'])
