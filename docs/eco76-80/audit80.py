"""ECO76–80. Offline bookkeeping for an immutable operational snapshot."""
from pathlib import Path
import sys,json,csv,hashlib
from decimal import Decimal as D
from datetime import datetime
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'end75'))
from ledger80 import ledger
from verify72 import run,check,near
def read(name):return json.loads((root/name).read_bytes(),parse_float=D)
def old():
    rows=list(csv.DictReader((root/'raw80/v2.csv').read_text().splitlines()))
    check(len(rows)==len({t['Einstieg Wien'] for t in rows})==14,'V2 coverage')
    for t in rows:
        a,b=[datetime.fromisoformat(t[k+' Wien']) for k in ('Einstieg','Ausstieg')]
        check(a.year==b.year==2026 and (b-a).total_seconds()==int(t['Dauer s']),'time')
    total=lambda k:sum(D(t[k+' USD'].replace(',','.')) for t in rows)
    return dict(n=len(rows),net=total('Netto'),cost=total('Kosten'),gaps=sum('Datenlücke' in t['Auslöser'] for t in rows),through=rows[-1]['Ausstieg Wien'],current=False)
def gold(c):
    out=[]
    for symbol in ['XAU/USD','XAU/USDT']:
        tr=[t for t in c['trades'] if t['symbol']==symbol]
        check(len({(t['agentId'],t['openedAt'],t['side'],t['entryPrice']) for t in tr})==1,'entry group')
        check(len({t['closedAt'] for t in tr})==len(tr),'duplicate')
        net=turnover=margin=0
        for t in tr:
            check(t['demo'] and t['fees']==0 and t['side']=='short' and t['quantity']>0 and
                  '2026-12'<=t['openedAt']<t['closedAt']<'2026-12-28','scope')
            q=t['quantity']
            x,y=q*t['entryPrice'],q*t['exitPrice']
            check(near(x-y,t['realizedPnl']),'gold cashflow')
            net+=x-y
            turnover+=x+y
            margin+=x/t['leverage']
        out.append(dict(symbol=symbol,legs=len(tr),entry=tr[0]['openedAt'],net=net,turnover=turnover,
                        margin_proxy=margin,break_even_bp=10000*net/turnover,
                        at7=net-turnover*D('.0007'),at14=net-turnover*D('.0014')))
    return out
def execution(g,timing):
    rows=[]
    check(len(g['rows'])==len(timing['rows'])==4 and not g['release'],'gate')
    for i,(r,t) in enumerate(zip(g['rows'],timing['rows']),1):
        check(i==r['n']==t['n'] and r['reference']==t['inputs_by'] and r['start']==t['at'],'clock')
        check(r['entry_ts']>r['reference']+1000 and r['entry_ts']<t['entry_print']<r['exit_ts']<1798758000000,'chronology')
        check(all(t[f] is None for f in ('receipt','decision','fill')) and r['actual'] is None,'unverified')
        for side,field in [('enter','buy'),('leave','sell')]:
            check(sum(q for p,q in r[side])==r['lots'] and sum(D(p)*q*10 for p,q in r[side])==D(r[field]),'fills')
        x,y=D(r['buy']),D(r['sell'])
        check(y-x-(x+y)*D('.0007')-D(r['funding'])==D(r['net']),'pnl')
        excess=x*D('1.0007')-D(r['cap'])
        stress=x*D('1.0014')+D(r['entry_impact'])-D(r['cap'])
        check((excess>0)==r['over'] and (stress>0)==r['stress_over'],'cap')
        rows.append(dict(n=i,signal_log_after_sim_s=D(t['entry_print']-r['entry_ts'])/1000,
                         excess=excess,stress_excess=stress,fill=None))
    return rows
def loss(a):
    f=(root/'raw80'/(a['branch']+'.json')).read_bytes()
    check(hashlib.sha1(b'blob '+str(len(f)).encode()+b'\0'+f).hexdigest()==a['source_blob_sha'],'git')
    b=json.loads(f,parse_float=D)
    check(not b['live'] and near(b['equity'],a['equity_usdt']) and b['closed']==a['closed'],'snapshot')
    cost=b['cost']
    flow=-b['funding']
    if b['mode']=='maker':
        new=sum(p['amount'] for p in b['positions'].values())
        mark=sum(p['qty']*p['mark'] for p in b['positions'].values())
        check(near(b['cash']+new*D('1.0002'),b['realized']+b['initial']) and near(b['cash']+mark*D('.9993'),b['equity']),'maker')
        cost-=new*D('.0002')
        flow+=sum(p['funding'] for p in b['positions'].values())
    else:check(not b['positions'],'basket open')
    n=a['realized_net_usdt']
    return dict(name=a['branch'],before=n+cost-flow,closed_cost=cost,funding=flow,net=n,open=b['net']-n,marked=b['net'],stress=b['equity_stress']-b['initial'])
def ranking():
    v=run()
    a=read('current75/report.json')['accounts']
    out=[]
    for b,r in zip(a,v['rows'],strict=True):
        check(b['branch']==r['branch'],'key')
        cap=b['initial_usdt']
        dd=b['max_drawdown_pct']
        stress=b['stress_total_usdt']
        if b['family']=='single':stress=r['marked']-r['fees']
        days=D(b['observed_ms']-b['start_ms'])/86400000
        extra={}
        if b['closed']:
            fee=loss(b)['closed_cost'] if b['family']=='maker' else r['fees']
            extra=ledger(root,b,fee,check,near)
            check(near(-extra['paid'],r['funding_cashflow']),'funding')
        out.append(dict(**extra,name=b['branch'],role=b['role'],capital=cap,days=days,closed=b['closed'],opened=b['open'],
            realized=r['realized'],marked=r['marked'],fees=r['fees'],funding=r['funding_cashflow'],
            pct=100*r['marked']/cap,stress_pct=100*stress/cap,dd=dd,
            ratio=100*stress/cap/dd if dd and b['closed'] else None))
    check(len(out)==25,'accounts')
    return sorted(out,key=lambda r:(not r['closed'],-r['stress_pct'],r['name']))
def audit():
    return dict(v2=old(),gold=gold(read('current75/cub.json')),algo=execution(read('gate60.json'),read('receive52.json')),
                losses=[loss(a) for a in read('current75/report.json')['accounts'] if a['family'] in ('basket','maker')],
                ranking=ranking(),release=False)
if __name__=='__main__':print(json.dumps(audit(),default=str,indent=2))
