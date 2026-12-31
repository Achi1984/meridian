"""TS91–93. Slot attribution, independent per-market deadlines, no imputation."""
import time
SLOT=900000
DEADLINE=300000
CRONS={f'{m} * * * *':m for m in (14,29,44,59)}
ASSETS=('ALGO-USDT-SWAP','WLD-USDT-SWAP')

def target(launched,cron):
    # Most recent eligible dispatch of this specific hourly cron, not nearest quarter.
    minute=CRONS[cron]
    trigger=launched//3600000*3600000+minute*60000
    if trigger>launched:
        trigger-=3600000
    return trigger+60000

def classify(slot,row,inst):
    if row['source']!='schedule':
        return 'manual'
    if row.get('slot',row['start']//SLOT*SLOT)!=slot:
        return 'wrong_slot'
    try:
        x=row['observations'][inst]
        b=x['raw']
        request,exchange,receipt=b['request'],int(b['book']['ts']),b['received']
        if b['instrument']!=inst or not slot<=row['start']<=b['started']<=request<=exchange<=receipt:
            return 'clock'
        if receipt>slot+DEADLINE:
            return 'late'
        if x['usable'] is not True or receipt-exchange>1000 or receipt-request>5000:
            return 'stale'
        return 'usable'
    except (KeyError,ValueError,TypeError):
        return 'gap'

def grid(rows,start,stop):
    if start%SLOT or stop%SLOT or start>=stop:
        raise ValueError('UTC quarter hours required')
    slots={s:[] for s in range(start,stop,SLOT)}
    for r in rows:
        if r['source']=='schedule':
            k=r.get('slot',r['start']//SLOT*SLOT)
            if k in slots:
                slots[k].append(r)
    result=[]
    for s,group in slots.items():
        state='duplicate' if group else 'missing'
        result.append(dict(slot=s,**{i:classify(s,group[0],i) if len(group)==1 else state for i in ASSETS}))
    return result
