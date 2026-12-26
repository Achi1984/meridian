"""MQ09. Only the archived ALGO market. No active service or orders."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from statistics import median
import csv, hashlib, json, zipfile, sys

HERE = Path(__file__).parent
DIGEST = '5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
STEP = 900000
START = 1792627200000
END = START + 5760 * STEP

def gate():
    if datetime.now(ZoneInfo('Europe/Vienna')).year >= 2027:
        raise ValueError('locked')

def signal(b, i):
    prev = b[i-1]
    return (prev['high'] >= 1.02*b[i-4]['open'] and prev['close'] < prev['open']
            and prev['close'] <= .995*prev['high']
            and prev['volume'] >= 1.5*median(x['volume'] for x in b[i-97:i-1]))

def cluster(indices):
    groups = {}
    last = -100
    key = 0
    for i in indices:
        if i <= last:
            raise ValueError('unordered')
        if i-last >= 96:
            key += 1
        groups[i] = key
        last = i
    return groups

def scan(b, rates, groups, start, stop, minutes, factor, capped=True):
    free, cash, pending = start, 1000., 0
    trades = []
    for i, episode in groups.items():
        if i < free or i >= stop or cash <= 0:
            continue
        j = i + minutes//15
        if j >= stop:
            pending += 1
            break
        free = j
        qty = (min(cash,1000.) if capped else 1000.) / b[i]['open']
        paid = qty*sum(t['open']*rates.get(t['time'],0) for t in b[i+1:j+1])
        cost = factor*.0007*qty*(b[i]['open']+b[j]['open'])
        net = qty*(b[j]['open']-b[i]['open'])-cost-paid
        trades.append((i,episode,net))
        cash += net
    return trades,pending

def stats(trades):
    groups = {}
    for _,episode,net in trades:
        groups[episode] = groups.get(episode,0.)+net
    wins = sorted((x for _,_,x in trades if x>0),reverse=True)
    total = sum(groups.values())
    return dict(n=len(trades),clusters=len(groups),net=round(total,4),
                ex3=round(total-sum(wins[:3]),4),
                ex_cluster=round(total-max([0.,*groups.values()]),4))

def annual():
    gate()
    data = json.loads((HERE/'annual.json').read_text())
    for item in data.values():
        for key in ['net','stress']:
            out = 'without3' if key=='net' else 'stress_without3'
            if any(not 0<t['at']<t['exit_time']<1796083200000 for t in item['removed']):
                raise ValueError('period')
            if abs(item[key]-sum(t[key] for t in item['removed'])-item[out])>1e-7:
                raise ValueError('exclusion')
        if abs(item['net']-item['fees']-item['stress'])>1e-7:
            raise ValueError('costs')

def run(path):
    gate()
    annual()
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('archive')
    with zipfile.ZipFile(path) as z:
        raw = json.loads(z.read('alt-results/ALGO.json'))
    b = raw['bars']
    r = {int(k):v for k,v in raw['rates'].items()}
    if [x['time'] for x in b]!=list(range(START,END,STEP)) or set(r)!=set(range(START,END,32*STEP)):
        raise ValueError('incomplete')
    groups = cluster(i for i in range(100,len(b)) if signal(b,i))
    rows = []
    journal = []
    for start,stop,reference in [(100,4032,{120:116.3508,240:169.8078}),
                                 (4032,5760,{120:297.7157,240:467.9812})]:
        def stamp(i):
            return datetime.fromtimestamp(b[i]['time']/1000,timezone.utc).isoformat()
        for m in [60,120,240,480]:
            if m in reference:
                nominal,_ = scan(b,r,groups,start,stop,m,1,False)
                if abs(stats(nominal)['net']-reference[m])>.0001:
                    raise ValueError('control')
            for factor in [1,2]:
                tr,p = scan(b,r,groups,start,stop,m,factor)
                for i,ep,net in tr:
                    journal.append(dict(entry=stamp(i),exit=stamp(i+m//15),episode=ep,
                                        minutes=m,cost_factor=factor,net=round(net,10)))
                rows.append(dict(start=stamp(start),end_inclusive=stamp(stop-1),minutes=m,
                                 cost_factor=factor,pending=p,**stats(tr)))
    for file,rows in [('periods.csv',rows),('journal.csv',journal)]:
        with (HERE/file).open('w',newline='') as out:
            w=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n')
            w.writeheader()
            w.writerows(rows)

if __name__=='__main__':
    run(sys.argv[1])
