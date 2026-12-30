"""Research only. Public OKX data, isolated outputs and no order adapter."""
import hashlib
import json
import math
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from forward_cohort import extend
from analysis_stats import evaluate, forward
from debate import votes_for, export_packets, import_votes
from scanner import scan
from challengers import compare, observe, NAMES
from attribution import research as study_costs
from alternate import diagnose
from sweep import BAR, DAY, VARIANTS, run, _check

HERE = Path(__file__).resolve().parent
MARKET = 'BTC-USDT-SWAP'
COST = dict(fee_bps=5, slip_bps=2, tick=0.1)
STEP = 32 * BAR


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def read(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def get(path, **args):
    url = 'https://www.okx.com/api/v5/' + path + '?' + urlencode(dict(instId=MARKET, **args))
    with urlopen(Request(url, headers={"User-Agent":"Meridian-paper/1","Accept":"application/json"}), timeout=15) as response:
        payload = json.loads(response.read(2_000_000))
    if payload['code'] != '0' or not payload['data']:
        raise ValueError('empty OKX response')
    return payload['data']


def history(start, end):
    """Fixed UTC grid. Reject incomplete, duplicate, off-grid or unconfirmed data."""
    candles, funding = {}, {}
    cursor = end
    while cursor > start:
        rows = get('market/history-candles', bar='15m', after=cursor, limit=100)
        for r in rows:
            t = int(r[0])
            if t < start:
                continue
            if t in candles or t >= cursor or r[8] != '1' or t % BAR:
                raise ValueError('invalid candle page')
            candles[t] = dict(time=t, **dict(zip(('open','high','low','close','volume'), map(float,r[1:6]))))
        cursor = min(int(r[0]) for r in rows)
        time.sleep(.25)
    cursor = end
    while cursor > start:
        rows = get('public/funding-rate-history', after=cursor, limit=100)
        for r in rows:
            t = int(r['fundingTime'])
            if t < start:
                continue
            rate = float(r['realizedRate'])
            if (r['instId'] != MARKET or not math.isfinite(rate) or abs(rate) >= 1
                    or t in funding or t >= cursor or t % STEP):
                raise ValueError('unsupported funding schedule')
            funding[t] = rate
        cursor = min(int(r['fundingTime']) for r in rows)
        time.sleep(.35)
    if set(candles) != set(range(start,end,BAR)) or set(funding) != set(range(start,end,STEP)):
        raise ValueError('incomplete history')
    bars = [candles[t] for t in sorted(candles)]
    _check(bars)
    return bars, funding


def measure(result, phase):
    variant = result['variant']
    if result['status'] != 'ok':
        return dict(variant=variant, phase=phase, status='Voten fehlen', trades=0,
                    net=None, ex_best=None, pf=None, drawdown=None)
    trades = result['trades']
    values = [t['net'] for t in trades]
    loss = -sum(min(v,0) for v in values)
    pf = sum(max(v,0) for v in values)/loss if loss else None
    return dict(variant=variant, phase=phase, trades=len(values), pf=pf, no_losses=not loss and sum(values)>0,
                net=result['equity']-1000, open=result['open'], drawdown=result['drawdown'],
                ex_best=sum(values)-max(values,default=0), **evaluate(trades),
                status='Stichprobe < 100' if len(values)<100 else 'Forschung')


def experiment(bars, rates, cache, journal, responses=()):
    start, end = bars[0]['time'], bars[-1]['time']+BAR
    cut = start + (end-start)*7//10//DAY*DAY
    rows, records, closed = [], {}, {}
    vote_error = None
    if responses:
        try:
            import_votes(cache, [r for r in responses if cache.get(str(r['time']),{}).get('responses',{}).get(r['role']) != r])
        except (ValueError,TypeError,KeyError,AttributeError) as e:
            vote_error = type(e).__name__
    all_votes = votes_for(bars,cache) if not vote_error else {}
    for phase, lo, hi, factor in [('train',start,cut,1),('holdout',cut,end,1),('stress',cut,end,2)]:
        subset = [b for b in bars if lo <= b['time'] < hi]
        charges = {k:v for k,v in rates.items() if lo <= k < hi}
        costs = dict(COST, fee_bps=COST['fee_bps']*factor, slip_bps=COST['slip_bps']*factor,
                     funding=charges)
        votes = {t:v for t,v in all_votes.items() if lo<=t<hi}
        data_id = digest([subset,charges])
        for variant in VARIANTS:
            key = phase+'-'+variant
            trial = dict(phase=phase, variant=variant, start=lo, end=hi, data=data_id,
                         fee=costs['fee_bps'], slip=costs['slip_bps'], tick=COST['tick'],
                         votes=digest(votes) if variant=='LS06' else None)
            try:
                result = run(subset,variant,costs,votes)
                row = measure(result,phase)
                records[key] = result
                if phase=='train' and result['status']=='ok':
                    closed[variant] = result['trades']
            except Exception as exc:
                row = dict(variant=variant,phase=phase,trades=0,status='Fehler: '+type(exc).__name__,
                           net=None,ex_best=None,pf=None,drawdown=None)
            rows.append(row)
            journal.append(dict(trial, outcome=row.copy()))
        if phase=='train':
            trial = dict(phase=phase,variant='LS07',start=lo,end=hi,data=data_id,
                         fee=costs['fee_bps'],slip=costs['slip_bps'],tick=COST['tick'],multiple=3)
            try:
                attribution, filtered = study_costs(subset,costs)
                records['train-LS07'] = filtered
                row = measure(filtered,phase)
                row['status'] = 'Nur Entwicklung'
            except Exception as exc:
                attribution = {}
                row = dict(variant='LS07',phase='train',status='Fehler: '+type(exc).__name__,
                           trades=0,net=None,ex_best=None,pf=None,drawdown=None)
            rows.append(row)
            journal.append(dict(trial,outcome=row.copy()))
            for label, multiplier in [('train',1),('train_stress',2)]:
                try:
                    paired = compare(subset,costs,multiplier)
                    if multiplier == 1 and paired['LS07'] != records['train-LS07']:
                        raise ValueError('control mismatch')
                except Exception as exc:
                    paired = {}
                    error = type(exc).__name__
                for name in NAMES:
                    if label=='train' and name=='LS07':
                        continue
                    if paired:
                        result = paired[name]
                        records[label+'-'+name] = result
                        row = measure(result,label)
                        row['status'] = 'Nur Entwicklung'
                        if name=='LS09':
                            row.update(attempts=result['attempts'],fills=result['fills'])
                    else:
                        row = dict(phase=label,variant=name,trades=0,status='Fehler: '+error,
                                   net=None,ex_best=None,pf=None,drawdown=None)
                    rows.append(row)
                    journal.append(dict(trial,variant=name,phase=label,fee=costs['fee_bps']*multiplier,
                                        slip=costs['slip_bps']*multiplier,
                                        maker_bps=2*multiplier if name=='LS09' else None,
                                        min_stop_bps=42,outcome=row.copy()))
    walk = forward(closed,start,cut)
    eligible = [r for r in rows if r['phase']=='train' and r['variant'] in VARIANTS and r['net'] is not None and r['trades']>=100]
    choice = max(eligible,key=lambda r:r['net'],default={}).get('variant')
    for r in rows:
        if r['phase']!='holdout' or r['trades']<100:
            continue
        stress = next(s for s in rows if s['phase']=='stress' and s['variant']==r['variant'])
        ok = (r['variant']==choice and r['net']>0 and r['ex_best']>0 and (r['no_losses'] or (r['pf'] or 0)>=1.2)
              and r['drawdown']<=.15 and stress['net'] is not None and stress['net']>0
              and all(k in r['regimes'] for k in ('up','down','flat')))
        r['status'] = 'Nur Prüfkandidat' if ok else 'Nicht qualifiziert'
    return dict(rows=rows, start=start, end=end, split=cut, training_choice=choice,
                attribution=attribution, costs=COST, walk_forward=walk, vote_error=vote_error,
                status='BTC-USDT-SWAP · 60 Tage, rollierend · Gebühren und Slippage modelliert · keine Freigabe'), records


def additions(bars,rates,out,report,records,journal):
    import desk
    start,end=bars[0]['time'],bars[-1]['time']+BAR
    costs=dict(COST,funding={t:v for t,v in rates.items() if start<=t<end})
    meta=report['desk']=dict(start=start,end=end,markets={},errors={})

    books,series_data = [],{}

    def add(result,factor,source,tick):
        phase='desk' if factor==1 else 'desk_stress'
        name=result['variant']
        row=measure(result,phase)
        row['status']='Nur Entwicklung'
        if name in ('LS11','LS12','LS11-OHLC'):
            row.update(busy=result.get('busy',0),attempts=result['attempts'],fills=result['fills'],counts=result.get('counts',{}))
            row['status']=('Kerzenmodell' if name.endswith('OHLC') else
                           'L2 unvollständig' if result['status']!='ok' else 'L2-Simulation')
            if result['status']!='ok':
                row['trades']=None
        records[phase+'-'+name]=result
        report['rows'].append(row)
        journal.append(dict(phase=phase,variant=name,start=start,end=end,data=source,tick=tick,
                            fee=5*factor,slip=2*factor,maker_bps=2*factor if 'attempts' in result else None,
                            outcome=row.copy()))
    try:
        seed=read(HERE/'ls11_evidence.json',{})['results']
        prior=read(out/'ls11.json',[])
        books=desk.refresh(bars,costs,seed+prior)
        (out/'ls11.json').write_text(encode(books))
        source=digest([bars,costs,books])
        for factor,result in desk.btc(bars,costs,books):
            add(result,factor,source,COST['tick'])
    except Exception as exc:
        meta['errors']['BTC']=type(exc).__name__
        journal.append(dict(phase='desk',market='BTC',outcome='blocked',reason=type(exc).__name__))
    for asset in ('ETH','SOL'):
        try:
            market=desk.transfer.run(asset,start,end,series_data)
            series=market.pop('results')
            meta['markets'][asset]=market
            for result in series:
                add(result,result['factor'],market['data'],market['tick'])
        except Exception as exc:
            meta['errors'][asset]=type(exc).__name__+(' '+str(exc)[:65] if isinstance(exc,ValueError) else '')
            journal.append(dict(phase='desk',market=asset,outcome='blocked',reason=type(exc).__name__))
    try:
        import quant
        quant.study(bars,costs,books,series_data.get('ETH-USDT-SWAP'),out,report,records,journal,digest)
    except Exception as exc:
        meta['errors']['LS15-25'] = type(exc).__name__
        journal.append(dict(phase='quant',outcome='blocked',reason=type(exc).__name__))
        print('LS15-25 blocked',type(exc).__name__,str(exc)[:100])
    print('Desk',encode(meta),encode([[r['variant'],r['trades'],r['net']] for r in report['rows']
                                      if r['phase'].startswith('desk')]))


# 15 minutes exceeds the complete verify job timeout (12 minutes).
LOCK = datetime(2026, 12, 31, 23, 45, tzinfo=timezone.utc)


def utc_now():
    return datetime.now(timezone.utc)


def frozen_hashes():
    base = ('sweep.py', 'risk.py')
    return tuple(digest([(HERE/p).read_text() for p in base + files])
                 for files in [('forward_cohort.py',), ('attribution.py', 'maker.py', 'challengers.py')])


def monitor(out, end):
    """Continue existing accounts only. No scoring, candidate creation or journal."""
    state = read(out/'forward.json', {})
    cohort = read(out/'challengers.json', {})
    revision, challenger = frozen_hashes()
    if not state or state['revision'] != revision or state['costs'] != COST:
        raise ValueError('missing or changed baseline')
    start, last = state['start'], state['until']
    if (not 0 < start < last <= end or start % DAY or last % DAY
            or set(state['accounts']) != set(VARIANTS[:-1])
            or len(state['bars']) != (last-start)//BAR
            or state['bars'][0]['time'] != start or state['bars'][-1]['time'] != last-BAR
            or set(map(int, state['rates'])) != set(range(start, last, STEP))):
        raise ValueError('invalid baseline archive')
    _check(state['bars'])
    if (not cohort or cohort['digest'] != challenger or cohort['costs'] != COST
            or not start <= cohort['start'] < cohort['until'] <= last
            or cohort['start'] % DAY or cohort['until'] % DAY
            or set(cohort['accounts']) != set(NAMES)):
        raise ValueError('missing or changed challengers')
    for account in [*state['accounts'].values(), *cohort['accounts'].values()]:
        if not isinstance(account.get('trades'), list):
            raise ValueError('missing trades')
    if end-last > 60*DAY:
        raise ValueError('archive gap too large')
    if last < end:
        bars, rates = history(last, end)
        state = extend(state, bars, rates, revision, COST)
        if state['until'] != end:
            raise ValueError('incomplete update')
    staged = {}
    if cohort['until'] < end:
        updated = observe(cohort, state, challenger, COST, end+DAY)
        # Finish both calculations before staging either file for publication.
        baseline, challenges = encode(state), encode(updated)
        if last < end:
            staged['forward.json'] = baseline
        staged['challengers.json'] = challenges
    return dict(status='current', until=end), staged


def main(snapshot, out, nightly):
    out.mkdir(exist_ok=True)
    now = utc_now()
    ms = int(now.timestamp()*1000)
    stamp = now.isoformat()
    try:
        discovery = read(snapshot,{})
        scanner = scan(discovery,ms,expand=True)
        if scanner['ranked'] == 1000 and not scanner.get('status') and 'invalid_snapshot_time' not in scanner['errors']:
            try:
                extra = diagnose(discovery)
                scanner.update(alternate=len(extra['marks']), secondary=extra)
            except Exception as exc:
                scanner['errors']['alternate_'+type(exc).__name__] = 1
    except Exception as exc:
        scanner = dict(errors={type(exc).__name__:1})
    if max(now, utc_now()) >= LOCK or (out/'operations.json').exists():
        info = dict(as_of=stamp, scanner=scanner, research_enabled=False, status='waiting')
        if (HERE/'STOP').exists() or (out/'STOP').exists():
            info.update(status='STOP')
        elif nightly or ms % DAY >= 3600000:
            try:
                progress, staged = monitor(out, ms//DAY*DAY)
            except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, RuntimeError) as exc:
                info.update(status='blocked', error=type(exc).__name__)
                print('::warning::V12 observation blocked', type(exc).__name__)
            else:
                # A filesystem failure must fail verify before artifact upload.
                for name, payload in staged.items():
                    (out/name).write_text(payload)
                info.update(progress)
        (out/'operations.json').write_text(encode(info))
        print('V12 operations only', info['status'])
        return
    report = read(out/'report.json',dict(trials=0,research=dict(rows=[],status='Noch kein Nachtlauf')))
    report.update(as_of=stamp, revision=os.getenv('GITHUB_SHA','local'))
    report['scanner'] = scanner
    journal = []
    if ms%DAY >= 3600000 and report['research'].get('end') != ms//DAY*DAY:
        nightly = True
    if (HERE/'STOP').exists() or (out/'STOP').exists():
        report['research'] = dict(rows=[],status='STOP · keine neue Simulation')
    elif nightly:
        end = ms//DAY*DAY
        cache = read(out/'debate.json',{})
        try:
            bars, rates = history(end-60*DAY,end)
            research, records = experiment(bars,rates,cache,journal,read(HERE/'responses.json',[]))
            report['research'] = dict(research,as_of=stamp)
            try:
                frozen = digest([(HERE/p).read_text() for p in ('sweep.py','risk.py','forward_cohort.py')])
                state = extend(read(out/'forward.json',{}),bars,rates,frozen,COST)
                (out/'forward.json').write_text(encode(state))
                research['rows'].extend(measure(v,'forward') for v in state['accounts'].values())
                report['research']['forward_start'] = state['start']
            except ValueError as exc:
                report['research']['forward_error'] = str(exc)
            if 'forward_error' not in report['research']:
                try:
                    revision = digest([(HERE/p).read_text() for p in
                                       ('sweep.py','risk.py','attribution.py','maker.py','challengers.py')])
                    cohort = observe(read(out/'challengers.json',{}),state,revision,COST,end+DAY)
                    (out/'challengers.json').write_text(encode(cohort))
                    report['research']['challenger_start'] = cohort['start']
                    research['rows'].extend(measure(v,'forward') for v in cohort['accounts'].values())
                except Exception as exc:
                    report['research']['challenger_error'] = str(exc)[:100]
            if len(bars)==60*96:
                try:
                    additions(bars[:42*96],rates,out,report['research'],records,journal)
                except Exception as exc:
                    report['research']['desk']=dict(errors={'desk':type(exc).__name__})
                    journal.append(dict(phase='desk',outcome='blocked',reason=type(exc).__name__))
            print('Challengers',encode([r for r in research['rows'] if r['variant'] in NAMES]))
            print('BTC comparison',encode([{k:r[k] for k in ('phase','variant','trades','net','drawdown','pf','status')}
                                            for r in research['rows'] if r['phase'] in ('holdout','stress')]))
            for name, value in [('debate',cache),('trades',records),('bull',export_packets(cache,'bull')),
                                ('bear',export_packets(cache,'bear')),('history',dict(bars=bars,rates=rates))]:
                (out/(name+'.json')).write_text(encode(value))
        except Exception as exc:
            reason = type(exc).__name__+' '+str(exc)[:100]
            report['research'] = dict(rows=[],status='Gesperrt · '+reason,as_of=stamp)
            journal.append(dict(outcome='blocked',reason=reason))
    if journal:
        with (out/'trials.jsonl').open('a') as file:
            for row in journal:
                report['trials'] += 1
                file.write(encode(dict(row,sequence=report['trials'],at=stamp,revision=report['revision']))+'\n')
    (out/'report.json').write_text(encode(report))
    shutil.copyfile(HERE/'index.html',out/'index.html')
    print(encode(dict(scanner={k:v for k,v in scanner.items() if k not in ('results','secondary')},
                      research=report['research']['status'],trials=report['trials'])))


def verified_sample(s):
    """Test shadow sampling separately from the external provider's rank completeness."""
    n = s.get('ranked',0)
    missing = s.get('missing_ranks',[])
    return (0 < n <= 1000 and n + len(set(missing)) == 1000
            and (not missing or s.get('status') == 'Unvollständig, nur Beobachtung')
            and s.get('fresh',0)+s.get('stale',0)==n
            and 0 < s.get('complete',0) <= s.get('attempted',0) <= s.get('mapped',0)
            and len(s.get('results',{})) == s['complete']
            and all(100 < item['rank'] <= 1000 and item['rank'] not in missing
                    and len(item['bars5m']) == 12 for item in s['results'].values()))


if __name__ == '__main__':
    import sys
    main(Path(sys.argv[1]),Path(sys.argv[2]),'--nightly' in sys.argv)
