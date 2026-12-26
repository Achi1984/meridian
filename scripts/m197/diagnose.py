"""Descriptive decomposition only, on unchanged account logs."""
from study7 import guard,save,Path,sys
import csv
from statistics import median

def run(root):
    guard()
    def load(name):
        with (root/(name+'.csv')).open() as f:return list(csv.DictReader(f))
    raw={x['signal']:x for x in load('signals')}
    by={(x['rule'],x['signal']):float(x['net']) for x in load('journal') if x['bps']=='7' and x['latency']=='0'}
    rows=load('review')
    result=[]
    for rule in ['extend','combo']:
        for period in ['before','2026']:
            v=[x for x in rows if x['rule']==rule and (x['year']=='2026')==(period=='2026')]
            matched=[x for x in v if x['extended']=='1' and x['control']]
            def total(key):return sum(float(x[key]) for x in v)
            worst=min(matched,key=lambda x:float(x['fixed']))
            result.append(dict(rule=rule,period=period,matched=len(matched),
              worse=sum(float(x['fixed'])<0 for x in matched),
              flipped=sum(float(x['control'])>0>=float(x['actual']) for x in matched),
              median_change=median(float(raw[x['signal']]['change']) for x in matched),
              median_draw_from_high=median(float(raw[x['signal']]['giveback']) for x in matched),
              delta=total('delta'),fixed=total('fixed'),other=total('other'),funding=total('funding'),fees=total('fees'),
              worst=worst['utc'],worst_fixed=worst['fixed'],fixed_ex_worst=total('fixed')-float(worst['fixed'])))
    save(root/'diagnosis.csv',result)
    out=[]
    for t,x in raw.items():
        if x['utc'].startswith('2026'):
            out.append(dict(utc=x['utc'],oi_change=x['oi'],breadth=x['breadth'],**{key:by.get((key,t),'') for key in
              ('base','extend','wait','combo','trend','perp','spot','strong','oi','funding','trail')},
              breadth_net=by.get(('breadth',t),'')))
    save(root/'year2026.csv',out)
if __name__=='__main__':run(Path(sys.argv[1]))
