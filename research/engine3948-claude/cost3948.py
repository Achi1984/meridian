"""PF181-190: eigene Offline-Gegenrechnung der Kostenzerlegung (#3948).
Nur read und groups aus study810. Replay, Statistik und Zerlegung sind neu."""
import sys
from collections import defaultdict
from math import fsum
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'guide810'))
from study810 import read,groups  # noqa: E402

CAP=100.
DAY=86400

def run(rows,dynamic,rank_mult=1):
    """Liefert Fills als dict (start,coin)->(Groesse,Netto1x,Kosten) in Reihenfolge."""
    book=defaultdict(float)   # (coin,Tag) -> Ranking-Gewinn
    busy={}                   # coin -> (frei_ab, Groesse)
    out={}
    order=sorted(rows,key=lambda r:(r['start'],0 if r['coin']=='WLD' else 1))
    for r in order:
        t,c=r['start'],r['coin']
        rival='SOL' if c=='WLD' else 'WLD'
        half=False
        if dynamic:
            d=t//DAY
            mine=fsum(book[c,k] for k in range(d-30,d) if (c,k) in book)
            other=fsum(book[rival,k] for k in range(d-30,d) if (rival,k) in book)
            half=mine<other
        f=.5 if half else 1.
        size=r['size']*f
        busy={k:v for k,v in busy.items() if v[0]>t}
        if c in busy or size+fsum(v[1] for v in busy.values())>CAP:
            continue
        if r['kind']=='miss':
            busy[c]=(t+60,size)
            continue
        busy[c]=(r['end'],size)
        cost=r['cost']*f
        net=r['gross']*f-cost
        book[c,r['end']//DAY]+=net-(rank_mult-1)*cost
        out[t,c]=(size,net,cost)
    return out

def stress(fill,mult=3):
    return fill[1]-(mult-1)*fill[2]

def total(fills,mult=3):
    return fsum(stress(v,mult) for v in fills.values())

def decompose(a,b,mult=3):
    """Differenz b-a der mult-fachen Nettosumme: Groesse, zusaetzlich, fehlend."""
    size=fsum(stress(b[k],mult)-stress(a[k],mult) for k in a.keys()&b.keys())
    added=fsum(stress(b[k],mult) for k in b.keys()-a.keys())
    missing=0.-fsum(stress(a[k],mult) for k in a.keys()-b.keys())
    return size,added,missing,len(a.keys()&b.keys()),len(b.keys()-a.keys()),len(a.keys()-b.keys())

def table(rows):
    res=[]
    for i,(tag,g) in enumerate(groups(rows)):
        for mode in (False,True):
            a=run(g,mode,1)
            b=run(g,mode,3)
            s,ad,mi,nc,na,nm=decompose(a,b)
            res.append([f'PF{181+2*i+mode}',tag,'PF173' if mode else 'Basis',len(a),len(b),total(a),total(b),total(b)-total(a),s,ad,mi,nc,na,nm])
    return res

def render(rows):
    head='ID Zeitraum Regel N1 N3 3×(1×Ranking) 3×(3×Ranking) Diff Größe Zusätzlich Fehlend gemeinsam plus minus'.split()
    lines=['# Engine3948 · Kostenzerlegung PF181–190','','| '+' | '.join(head)+' |','|'+'---|'*len(head)]
    for r in table(rows):
        lines.append('| '+' | '.join(f'{x:.3f}' if isinstance(x,float) else str(x) for x in r)+' |')
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    print(render(list(read())),end='')
