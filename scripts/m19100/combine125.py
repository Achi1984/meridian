"""M19.124/125 offline account comparison and separate weekly M18.25 bridge."""
import csv
from datetime import datetime, timezone
from pathlib import Path
from hashlib import sha256
import sys
import short125
import transfer120
from portfolio120 import START,RESET,WEEK,algo,btc,monday,simulate,write
from weeks import prepare,weekly,top5,summarize,NAMES
from history import guard
from filters125 import passed

def report(period,bp,model,name,base,other,combined):
    a,b = weekly(base),weekly(other)
    losses = [w for w,v in a.items() if v<0]
    excluded=top5(a)
    ref=summarize(base,excluded)
    s=summarize(combined,excluded)
    return dict(period=period,bp=bp,model=model,peer=name,peer_n=len(other),
                base_net=ref['total'],base_ex5=ref['own'],base_dd=ref['dd_pct'],
                peer_net=sum(v for _,v in other),peer_ex5=summarize(other,excluded)['own'],
                base_loss=len(losses),peer_wins=sum(b.get(w,0)>0 for w in losses),
                shared_loss=sum(b.get(w,0)<0 for w in losses),
                peer_in_losses=sum(b.get(w,0) for w in losses),
                net=s['total'],ex5=s['own'],ex_base5=s['common'],dd=s['dd_pct'],
                passes=passed(s,ref))


def archive():
    guard()
    file=Path(__file__).with_name('m1825_input.csv')
    if sha256(file.read_bytes()).hexdigest()!='dc1904b2eadef9d1af02e56a547f7811b174859d67d9ea6124dfec9a8d2ddb05':
        raise ValueError('M18.25 input')
    data={}
    with file.open() as f:
        for i,row in enumerate(csv.DictReader(f)):
            ts=int(datetime.fromisoformat(row['week']).replace(tzinfo=timezone.utc).timestamp()*1000)
            guard(ts+WEEK)
            if ts!=START+i*WEEK:
                raise ValueError('unmatched weeks')
            data[ts]={7:float(row['c1_all_alpha']),14:float(row['c2_all_alpha'])}
    if len(data)!=153:
        raise ValueError('week count')
    return data


def bridge(items,series,bp,model,start,stop):
    # Restrict to full paired weeks. Neither interpolate nor rescale missing data.
    raw = simulate({'ALGO':algo(items,start)},bp,start)[0]
    a = {}
    for ts,pnl in raw:
        if start<=ts<stop:
            w=monday(ts)
            a[w]=a.get(w,0.)+pnl
    axis=range(start,stop,WEEK)
    if any(w not in series for w in axis):
        raise ValueError('missing week')
    x=[(w,a.get(w,0.)) for w in axis]
    y=[(w,series[w][bp]) for w in axis]
    combined=[(w,(a.get(w,0.)+series[w][bp])/2) for w in axis]
    fmt=lambda t:datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
    return report(fmt(start)+' to '+fmt(stop-1),bp,model,'M18.25',x,y,combined)


def run(root):
    items=prepare(root/'m198out',root/'m194/ALGO_bars.json',root/'m195/paths')
    old=archive()
    transfer=transfer120.streams(root)
    peers={**short125.streams(root),'SOL_OI':transfer['SOL_OI'],'DOGE_OI':transfer['DOGE_OI'],
           'BTC':btc(root/'m193/BTC_spot.npz'),'Cash':[]}
    rows,prior=[],[]
    for start,period in [(START,'2024-26'),(RESET,'2026')]:
        for bp in (7,14):
            for name in NAMES:
                stream={'ALGO':algo(items[name],start)}
                base=simulate(stream,bp,start)[0]
                for label,series in peers.items():
                    peer={label:series}
                    other=simulate(peer,bp,start)[0]
                    combined=simulate({**stream,**peer},bp,start)[0]
                    rows.append(report(period,bp,name,label,base,other,combined))
                first=monday(start+WEEK-1)
                for stop in (max(old),max(old)-WEEK):
                    prior.append(bridge(items[name],old,bp,name,first,stop))
    return rows,prior


if __name__=='__main__':
    rows,prior=run(Path(sys.argv[1]))
    write('combine125.csv',rows)
    write('weekly125.csv',prior)
