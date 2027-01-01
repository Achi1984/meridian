"""Partial identification of 7 bp outcomes. Never creates OI observations."""
import itertools
from replay import check_inputs, breadth, simulate, panel, csv, json, MON, DAYS, Path
from datetime import date


def bounds():
    d = panel()
    _,plan = check_inputs(d)
    div = breadth(d)
    with open('alerts.csv') as f:
        flags = {(r['coin'],date.fromisoformat(r['decision'])):
                 float(r['fund7'])>0 and float(r['oi7'])>0 for r in csv.DictReader(f)}
    holes = [('BTC',DAYS[j]) for t in MON if plan[t]
             for j in range(t,min(t+7,len(DAYS))) if ('BTC',DAYS[j]) not in flags]
    if len(holes)>12:
        raise ValueError('too many paths for enumeration')
    report = {'missing_decisions':[str(x[1]) for x in holes],'paths':2**len(holes)}
    for mode in ('daily','both','restore'):
        end,dd = [],[]
        for path in itertools.product((False,True),repeat=len(holes)):
            r,_,_ = simulate(d,plan,div,{**flags,**dict(zip(holes,path))},mode,7,0)
            end.append(r['end'])
            dd.append(r['dd'])
        report[mode] = {'end':[min(end),max(end)],'dd':[min(dd),max(dd)]}
    Path('bounds.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    bounds()
