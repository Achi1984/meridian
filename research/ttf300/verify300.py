"""Offline reconciliation and optional rolling replay of the forward interface."""
from run300 import *


def audit():
    results = json.loads(Path('results.json').read_text())
    for name,digest in results['hashes'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
    with open('weekly.csv') as file:
        weekly = list(csv.DictReader(file))
    with open('daily.csv') as file:
        daily = list(csv.DictReader(file))
    if len(weekly)!=1566 or len(daily)!=1826:
        raise ValueError('calendar')
    for label in ('original','transfer'):
        for mode in MODES:
            r = results[label]['7bp_lag0'][mode]
            w = [x for x in weekly if x['panel']==label and x['mode']==mode]
            if len(w)!=261 or any(row['monday']!=str(DAYS[t]) for row,t in zip(w,MON)):
                raise ValueError('weeks')
            high,dd = 1000.,0.
            for j,row in enumerate(daily):
                if row['date']!=str(DAYS[START+j]):
                    raise ValueError('date')
                v = float(row[label+'_'+mode])
                high = max(high,v)
                dd = min(dd,v/high-1)
            final = 1000*math.prod(1+float(x['ret']) for x in w)
            if round(dd*100,3)!=r['dd'] or abs(final-v)>1e-6 or round(final,2)!=r['end']:
                raise ValueError((label,mode))
    print('OK 6 curves and 1566 weeks')
    return weekly


def rolling(weekly):
    d = panel()
    plan,hot,_,bear,_ = engine.prepare(d)
    prior = {m:[r for r in weekly if r['panel']=='original' and r['mode']==m] for m in MODES}
    n = 0
    for j,m in enumerate(MON):
        for t in range(m,min(m+7,len(DAYS))):
            start = m-228
            payload = dict(day=str(DAYS[t]),dates=list(map(str,DAYS[start:t])),
                           bars={k:d[k][start:t] for k in COINS},
                           hot=hot[m],asof=str(DAYS[m-2]))
            result = forward(payload)
            target = {} if bear[m] else {k:x*(.5 if hot[m] else 1.) for k,x in plan[m].items()}
            if result['monday_targets']!=target:
                raise ValueError(('target',DAYS[t]))
            for mode in MODES:
                cut = prior[mode][j]['cut']
                expected = cut if cut and cut<=str(DAYS[t]) else None
                if result['first_cut'][mode]!=expected:
                    raise ValueError((mode,DAYS[t]))
            n += 1
    print('OK',n,'as-of replays')


if __name__=='__main__':
    weeks = audit()
    if '--rolling' in sys.argv:
        rolling(weeks)
