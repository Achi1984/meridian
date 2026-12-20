"""Fixed volume and directional flow gates on identical historical maker opportunities."""
import os,sqlite3,sys,time,json
from maker_volume import VolumeDepth,VolumeMaker,volume_gate
from engine import mid

def accept(rows,d,volume,flow):
    if len(rows)<301:
        return False
    if volume:
        reason,data=volume_gate(rows)
        if reason or (data['relative60'] or 0)<1:
            return False
    if flow:
        recent=list(rows)[-10:]
        total=sum(e['buy']+e['sell'] for e in recent)
        signed=sum(e['buy']-e['sell'] for e in recent)
        if total<=0 or d*signed<.30*total or d*(mid(rows[-1])-mid(rows[-61]))<=0:
            return False
    return True

def run(db,start,end):
    base=VolumeMaker()
    arms={(a,b):VolumeDepth() for a,b in [(1,0),(0,1),(1,1)]}
    t=start-1
    while t<end:
        rows=db.execute('select ts,batch from ticks where ts>? and ts<=? order by ts limit 100',(t,end)).fetchall()
        if not rows or (t==start-1 and rows[0][0]!=start):
            raise ValueError('incomplete')
        for t,raw in rows:
            group=json.loads(raw)
            events={e['symbol']:e for e in group}
            n,f=base.orders,base.filled
            base.observe(group)
            o=base.order
            for key,arm in arms.items():
                new=base.orders>n and bool(o) and accept(base.hist[o['symbol']],o['d'],*key)
                arm.observe(base,events,new,base.filled>f)
        time.sleep(.025)
    results=[]
    for arm in [base.volume,*arms.values()]:
        if arm.halted or base.depth_test.halted:
            raise ValueError('halted')
        results.append([arm.trades,arm.wins,round(arm.fees+arm.spread+arm.slip,5),round(arm.cash-1000,5),bool(arm.pos)])
    print('flow',start,end,results)

if __name__=='__main__':
    os.nice(17)
    db=sqlite3.connect('file:/data/scalper-v1/ledger.sqlite?mode=ro',uri=True)
    db.execute('pragma query_only=ON')
    for s in sys.argv[1:]:
        run(db,*map(int,s.split('-')))
