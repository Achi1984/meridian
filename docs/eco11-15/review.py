"""Frozen operational records only. Usage: python3 -B review.py > result.json"""
from pathlib import Path
from datetime import datetime
import hashlib,json,sys,math
import verify
BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/'src'),str(BASE/'next')]
import audit,evidence

def check(ok):
    if not ok:
        raise ValueError('inconsistent evidence')

def stress(net,fees,impact,flow,volume):
    check(all(map(math.isfinite,(net,fees,impact,flow,volume))) and
          volume>0 and fees>=0 and impact>=0)
    # Double each debit, never increase credits. Fixed quantities and turnover.
    after=net-fees-impact+min(0,flow)
    return dict(model=net,stress=after,additional_bp=max(0,net)*10000/volume,
                stress_additional_bp=max(0,after)*10000/volume,
                executable_net=None,decision='BLOCKED')

def positions(accounts):
    out=[]
    for a in accounts:
        if not a['open']:continue
        raw=(BASE/'states'/(a['branch']+'.json')).read_bytes()
        check(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==a['source_blob_sha'])
        state=json.loads(raw)
        check(len(state['positions'])==a['open'] and abs(state['equity']-a['equity_usdt'])<1e-6)
        for ticker,p in state['positions'].items():
            check(min(p['qty'],p['mark'],p['entry'])>0)
            out.append(dict(account=a['branch'],asset=ticker,observed=a['observed_ms'],
                       entry=p['qty']*p['entry'],mark=p['qty']*p['mark'],side=p.get('side')))
    check(len(out)==7)
    return dict(records=out,entry=sum(x['entry'] for x in out),mark=sum(x['mark'] for x in out),
                joint_margin=None,portfolio_peak=None)

def run():
    root=BASE/'input'
    data=audit.review(root)
    rows,proof=evidence.collect(root,BASE/'src')
    alt=verify.verify(root)
    check(abs(float(alt.pop('combined_peak'))-proof['peak_all'])<1e-6 and
          set(alt)==set(data['focus']) and proof['matched_books']==0)
    ledger=json.loads((root/'wld.json').read_text())['accounts']['baseline']['ledger']
    wld={evidence.stamp(w['entry_ms']):w for w in ledger}
    books={}
    for b,x in data['focus'].items():
        y=alt[b]
        bytime={evidence.stamp(f['t']):f for f in x['fills']}
        items=[r for r in rows if r['book']==b]
        check(len(items)==len(bytime)==y['trades']==y['late_entries']==y['late_exits'])
        for key,k in [('turnover','volume'),('net','net'),('fees','fees'),('slip','impact'),
                      ('gross','gross'),('headroom_bp','signed_bp')]:
            check(abs(x[key]-float(y[k]))<1e-7)
        check(abs(x['flow']+float(y['funding_paid']))<1e-7)
        for r in items:
            f=bytime[r['start_utc']]
            check(r['delay_ms']>0 and r['exit_delay_ms']>0)
            r.update(model=f['net'],volume=f['turnover'],additional_bp=max(0,f['net'])*10000/f['turnover'])
            if b=='WLD':
                w=wld[r['start_utc']]
                r.update(after_open_bar=r['delay_ms']>=1800000,
                         same_bar=w['entry_ms']==w['exit_bar_ms'],
                         bar_received=evidence.stamp(w['entry_receipt_ms']),reason_exit=w['reason'])
            else:
                r.update(job_after_bar=r['delay_ms']>=900000)
        books[b]=dict(stress(x['net'],x['fees'],x['slip'],sum(min(0,f['flow']) for f in x['fills']),x['turnover']),
                      n=len(items),fees=x['fees'],impact=x['slip'] if b=='WLD' else None,
                      funding_credit_signed=x['flow'],volume=x['turnover'],
                      profitable=sum(r['model']>0 for r in items))
        check(abs(books[b]['stress']-float(y['stress']))<1e-7)
    return dict(books=books,positions=positions(json.loads((root/'report.json').read_text())['accounts']),
                evidence=proof,records=rows,state='LOCKED')

if __name__=='__main__':
    print(json.dumps(run(),allow_nan=False,indent=2))
