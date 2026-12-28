"""ECO102. Recalculate 2026 closed legs. Run python independent.py."""
from decimal import Decimal as D, getcontext
from pathlib import Path
import json

getcontext().prec = 42
root = Path(__file__).resolve().parent.parent
groups = {}
checks = {}
def read(path):
    return json.loads((root/path).read_text(), parse_float=D)
def year(t):
    return 1767225600000 <= t < 1798761600000
def check(key, calc, ref):
    gap = abs(calc-ref)
    checks[key] = max(checks.get(key, D(0)), gap)
    if gap > D('1e-9'):
        raise ValueError((key,calc,ref))
def add(name,gross,fees,funding,reported,impact=D(0)):
    net = gross-fees-funding-impact
    check('net',net,reported)
    groups.setdefault(name,[]).append(dict(gross=gross,fees=fees,funding_paid=funding,impact=impact,net=net))
def events(d):
    for f in sorted(d.glob('*.json')):
        yield from read(f)

later=list(events(root/'raw85/events'))
maker='v12-maker108'
for folder in sorted((root/'raw80').glob('v12-*')):
    if not folder.is_dir():
        continue
    name=folder.name
    seen=set()
    for x in list(events(folder))+(later if name==maker else []):
        if x['action']!='exit':
            continue
        p=x.get('position',x)
        end=x.get('exit_time',x['at'])
        if not (year(end) and year(p['at'])):
            continue
        uid=(x.get('coin'),p['at'],end)
        if uid in seen:
            raise ValueError(uid)
        seen.add(uid)
        a=p['entry']
        b=p['mark'] if name==maker else x['price']
        q=p['qty'] if 'qty' in p else p['amount']/a
        gross=q*(b-a)
        debit=p['funding']
        ef=q*a*D('0.0002' if name==maker else '0.0007')
        xf=q*b*D('0.0007')
        if 'cost' in x:
            check('cost',ef+xf,x['cost'])
        else:
            check('entry_fee',ef,x['entry_fee'])
            check('exit_fee',xf,x['exit_fee'])
            check('gross',gross,x['gross'])
        if name==maker and x in later:
            z,=[f for f in later if f['action']=='funding' and f['coin']==x['coin'] and p['at']<=f['at']<=end]
            check('later_funding',q*z['price']*z['rate'],z['paid'])
            check('later_funding',debit,z['paid'])
        add(name,gross,ef+xf,debit,x['net'])

for x in read('raw95/gold.json'):
    if not all(x[k].startswith('2026-') for k in ('openedAt','closedAt')):
        continue
    s={'short':-1,'long':1}[x['side']]
    gross=s*x['quantity']*(x['exitPrice']-x['entryPrice'])
    check('gold_fees',x['fees'],0)
    add(x['symbol'],gross,x['fees'],D(0),x['realizedPnl'])

w=read('raw100/wld-breakout-forward.json')
rules=w['rules']
acct=w['accounts']['baseline']
label=w['instrument']
for x in acct['ledger']:
    if not (year(x['entry_ms']) and year(x['exit_bar_ms'])):
        continue
    s=x['side']
    a,b=x['entry_fill'],x['exit_fill']
    q=rules['stake_usdt']/a
    i=rules['impact_per_side']
    mid_in,mid_out=a/(1+s*i),b/(1-s*i)
    gross=s*q*(mid_out-mid_in)
    impact=q*(mid_in+mid_out)*i
    fees=q*(a+b)*rules['fee_per_side']
    check('wld_fee',fees,x['fees'])
    check('wld_impact',impact,x['slippage'])
    check('wld_gross',gross,x['gross'])
    add(label,gross,fees,x['funding_paid'],x['net'],impact)

def totals(rows):
    result={k:sum(r[k] for r in rows) for k in rows[0]}
    nets=sorted([r['net'] for r in rows],reverse=True)
    result.update(trades=len(rows),wins=sum(n>0 for n in nets),
                  double_cost_net=result['net']-result['fees']-result['impact'],
                  ex_best=result['net']-nets[0])
    if len(nets)>=3:
        result['ex_top3']=result['net']-sum(nets[:3])
    return result
out={name:totals(rows) for name,rows in groups.items()}
for k in ['fees','funding_paid','net','trades','wins','impact','ex_top3']:
    check('wld_total_'+k,out[label][k],acct[{'impact':'slippage','ex_top3':'net_ex_top3'}.get(k,k)])
print(json.dumps(dict(closed_2026=out, max_abs_error=checks,
    scope=['Separate journals, no pooling. Open marks, alternatives, comparisons and non-exits excluded.',
           'Funding from journals, only later PUMP and NEAR independently repriced. Gold funding absent, assumed zero. Gold counts exit legs.',
           'WLD mids inferred from fills. Double cost doubles fees and impact, holding funding fixed.']),
    default=lambda n:format(n,'.12f') if abs(n)>D('1e-9') else str(n.normalize()),indent=2,sort_keys=True))
