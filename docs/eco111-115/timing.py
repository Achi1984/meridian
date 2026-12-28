"""Read-only evidence classification. All timestamps in epoch milliseconds."""
LIMIT=1798758000000
def need(test,reason):
    if not test:raise ValueError(reason)
def tick(t):need(type(t)==int and 0<t<LIMIT,'clock')
def chain(key,model,events):
    """Intervals are inclusive. Unknown clock error is not equivalent to zero."""
    tick(model)
    if not events:return 'missing'
    stages=['bar_final','received','signal','decision','arrival','fill']
    need(len(events)==len(stages),'incomplete')
    previous=None
    uncertain=False
    for stage,e in zip(stages,events):
        need(e['key']==key and e['stage']==stage,'identity')
        lo,hi=e['lower'],e['upper']
        tick(lo);tick(hi)
        need(lo<=hi,'bounds')
        if previous is not None:
            need(hi>=previous[0],'reversed')
            uncertain |= lo<previous[1]
        previous=max(lo,previous[0]) if previous else lo,hi
    if previous[0]>model:return 'model_precedes_fill'
    if previous[1]<model:return 'model_after_fill'
    return 'uncertain' if uncertain or previous[0]!=previous[1] else 'time_only'
def wld(s,refs):
    need(s['mode']=='forward_paper' and s['orders_placed'] is False and s['instrument']=='WLD-USDT-SWAP','scope')
    a=s['accounts']['baseline']
    rows=a['ledger']
    need(len(rows)==len(refs)==18 and a['position'] and s['rules']['bar_minutes']==30,'window')
    result=[]
    for i,r in enumerate(rows+[a['position']],1):
        t=r['signal_ms']
        obs=r['signal_observed_ms']
        log=r['entry_receipt_ms']
        for v in (t,obs,log):tick(v)
        need(t==r.get('entry_ms',r.get('entryAt')) and t%1800000==0 and t<=obs<=log,'sequence')
        need(r['entry_catchup']==(log>=t+3600000),'batch flag')
        key='WLD/'+str(t)
        x=dict(n=i,key=key,open=i>len(rows),model=t,observed=obs,logged=log,
               lag=obs-t,after_bar=obs>=t+1800000,same_batch=obs==log,execution=chain(key,t,[]))
        if i<=len(rows):
            f=refs[i-1]
            need((f['n'],f['signal'],f['received'],f['reason'])==(i,obs,log,r['reason']),'reference')
            if f['stop'] is not None:
                tick(f['stop'])
                x.update(stop_after_signal=f['stop']-obs,stop_before_log=log-f['stop'])
        result.append(x)
    need(len(set(x['key'] for x in result))==19,'duplicate')
    return result
def algo(clock,receipts):
    need(len(clock)==len(receipts)==4,'windows')
    out=[]
    for a,r in zip(clock,receipts):
        t=a['start']
        key='ALGO240/'+str(t)
        for v in (t,a['T'],r['entry_print']):tick(v)
        need(a['signal'] and a['raw_bars']==97 and a['tail']==r['prior_tail'] and
             a['job']==r['prior_job'] and t==r['at'] and t<=a['T']==r['inputs_by']<r['entry_print'],'link')
        need(all(v is None for v in [a['order'],a['receipt'],r['receipt'],r['decision'],r['fill']]),'reassess')
        out.append(dict(key=key,model=t,inputs_by=a['T'],posted=r['entry_print'],
                        lag_to_log=a['T']-t,log_to_post=r['entry_print']-a['T'],execution=chain(key,t,[])))
    need(len(set(x['key'] for x in out))==4,'duplicate')
    return out

class OfflineCapture:
    """Synthetic replay only. Never uses the local clock or contacts an exchange."""
    def __init__(self):
        self.events={}
    def append(self,key,stage,clock_ms,error_ms,seq):
        tick(clock_ms)
        need(type(error_ms)==int and error_ms>=0 and type(seq)==int,'calibration')
        need(key.startswith(('ALGO240/','WLD/')) and key.split('/')[1].isdigit(),'key')
        tick(int(key.split('/')[1]))
        tick(clock_ms-error_ms);tick(clock_ms+error_ms)
        stream=self.events.setdefault(key,[])
        need(0<=seq<6 and stage==['bar_final','received','signal','decision','arrival','fill'][seq],'stage')
        event=dict(key=key,stage=stage,lower=clock_ms-error_ms,upper=clock_ms+error_ms)
        if seq<len(stream):
            need(stream[seq]==event,'conflicting duplicate')
            return False
        need(seq==len(stream),'gap')
        need(all(p['lower']<=event['upper'] for p in stream),'reversed')
        stream.append(event)
        return True
