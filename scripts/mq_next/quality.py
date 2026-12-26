"""MQ07/10. Use only the numbered historical #2319 snapshot."""
from collections import defaultdict, Counter
import csv, json, sys
from pathlib import Path
from itertools import combinations
from datetime import datetime
from zoneinfo import ZoneInfo
from hashlib import sha256

HERE=Path(__file__).parent
ZONE=ZoneInfo('Europe/Vienna')
STOP=int(datetime(2027,1,1,tzinfo=ZONE).timestamp()*1000)
H=3600000

def guard():
    if datetime.now(ZONE).year>=2027:
        raise ValueError('locked')

def duration(a,b):
    changes=defaultdict(lambda:[0,0])
    for i,spans in enumerate([a,b]):
        for s,e in spans:
            if type(s)!=int or type(e)!=int or not 0<=s<e<STOP:
                raise ValueError('invalid dates')
            changes[s][i]+=1
            changes[e][i]-=1
    prev=total=x=y=0
    for t,(dx,dy) in sorted(changes.items()):
        if x and y:
            total+=t-prev
        x+=dx
        y+=dy
        prev=t
    return total

def load():
    guard()
    books=defaultdict(list)
    with (HERE/'intervals.csv').open() as f:
        for i,c,r,a,b in list(csv.reader(f))[1:]:
            books[int(i)].append((c,int(r),int(a),int(b)))
    for row,book in zip([2,1,0,9],json.loads((HERE/'../mq/input/algo_trades.json').read_text())):
        if [240,120,60,0,0,0,0,0,0,480][row]!=book['minutes']:
            raise ValueError('order')
        for t in book['trades']:
            books[row].append(('ALGO',1,t['at'],t['exit_time']))
    for t in json.loads((HERE/'../mq/input/books.json').read_text())['wld']:
        books[33].append(('WLD',t['side'],t['entry_ms'],t['exit_bar_ms']))
    for trades in books.values():
        for c,r,a,b in trades:
            if not c or r not in [-1,1] or not 0<a<=b<STOP:
                raise ValueError('bad input')
    return books

def pairs(books,verify=None):
    books={k:[t for t in v if t[2]<t[3]] for k,v in books.items()}
    for i,j in combinations(sorted(books),2):
        a,b=books[i],books[j]
        def spans(tape,key=None):
            return [(s,e) for c,r,s,e in tape if s<e and (key is None or key==(c,r))]
        def overlap(x,y):
            v=duration(x,y)
            if verify and verify(x,y)!=v:
                raise ValueError('reference mismatch')
            return v
        both=overlap(spans(a),spans(b))
        same=opposite=0
        for c,r in sorted({x[:2] for x in a}):
            u=spans(a,(c,r))
            same+=overlap(u,spans(b,(c,r)))
            opposite+=overlap(u,spans(b,(c,-r)))
        def entries(tape,scale):
            return {(c,r,s//scale) for c,r,s,_ in tape}
        exact=len(entries(a,1)&entries(b,1))
        hour=len(entries(a,H)&entries(b,H))
        near=sum(any(c==d and r==q and abs(s-t)<24*H for d,q,t,_ in b) for c,r,s,_ in a)
        yield [i,j,exact,hour,near,both,same,opposite,int(sorted(a)==sorted(b))]

def quality(i,row,book,others):
    n=int(float(row['Abschlüsse'])) if row['Abschlüsse'] else None
    if n is None:
        return 'Abschlüsse unbekannt'
    if n==0:
        return 'Keine Abschlüsse'
    if not book:
        return 'Zeitverlauf fehlt'
    if i==33:
        return 'Ein Zeitintervall fehlt, Ausführung unbelegt'
    if len(book)!=n or any(s>=e for _,_,s,e in book):
        return 'Zeitverlauf lückenhaft'
    if i in (44,45,46):
        return 'Funding offen'
    if others:
        return 'Identische Zeitverläufe'
    return 'Zeitverlauf geprüft'

def private(path,books,result):
    guard()
    if sha256(path.read_bytes()).hexdigest()!='929ad73b48514621b8f0ab3839f25639260b87cdd9b9a8190b5052a859b15936':
        raise ValueError('different snapshot')
    rows=list(csv.DictReader(path.open(encoding='utf-8-sig'),delimiter=';'))
    duplicate=defaultdict(list)
    for i,j,*x in result:
        if x[-1]:
            duplicate[i].append(j)
            duplicate[j].append(i)
    counts=Counter()
    with Path('Meridian_MQ10_2026-12-26.csv').open('w',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['ID','Gruppe','Konto','Stand Wien','Abschlüsse','Intervalle > 0','Befund','Gleiche Intervalle (IDs)','2× Kosten ausgewiesen','Offene Positionen','Hinweis aus Register'])
        for i,row in enumerate(rows):
            b=books.get(i,[])
            status=quality(i,row,b,duplicate[i])
            counts[status]+=1
            w.writerow([i,row['Gruppe'],row['Konto'],row['Stand'],row['Abschlüsse'],sum(e>s for _,_,s,e in b),status,', '.join(map(str,duplicate[i])), 'ja' if row['Stress_2x'] else 'offen',row['Offen'],row['Hinweis']])
    print(counts)

if __name__=='__main__':
    books=load()
    reference=None
    if '--check' in sys.argv:
        from reference import overlap as reference
    result=list(pairs(books,reference))
    with (HERE/'pairs.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('i j exact utc_hour i_within_24h union_overlap_ms same_asset_side_ms opposite_asset_side_ms identical'.split())
        w.writerows(result)
    print(len(books),sum(map(len,books.values())),len(result),sum(r[2]>0 for r in result),sum(r[6]>0 for r in result),sum(r[7]>0 for r in result))
    print([(r[0],r[1]) for r in result if r[-1]])
    if '--rank' in sys.argv:
        private(Path(sys.argv[sys.argv.index('--rank')+1]),books,result)
