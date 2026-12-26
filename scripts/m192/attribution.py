"""Descriptive decomposition, not a trading rule."""
from study import *
def split(journal,folder,out):
    guard()
    with journal.open() as f:
        rows=list(csv.DictReader(f))
    result=[]
    for s in SYMS:
        b=market(folder/(s+'.json')).b
        for period in ('prior305','last60'):
            a=[r for r in rows if r['run']==s+'_base_7_1000.0_0' and (int(r['entry_ms'])<START)==(period=='prior305')]
            net=[float(r['net']) for r in a]
            notional=[float(r['qty'])*b[int(r['i'])]['open'] for r in a]
            w=[x for x in net if x>0]
            l=[x for x in net if x<=0]
            result.append(dict(asset=s,period=period,n=len(a),win_n=len(w),
                win_pct=round(100*len(w)/len(a),3),mean_win=round(sum(w)/len(w),4) if w else '',
                mean_loss=round(sum(l)/len(l),4) if l else '',median=round(median(net),4),
                mean_net_bp=round(10000*sum(x/n for x,n in zip(net,notional))/len(a),3),
                top3=round(remove(net,3),4),no3=round(sum(net)-remove(net,3),4)))
    save(out,result)
if __name__=='__main__': split(*map(Path,sys.argv[1:]))
