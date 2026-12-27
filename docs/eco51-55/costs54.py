"""Reconcile prior operating price references, never report fills."""
from sizing53 import ROOT,sys,load,D,check,json
sys.path.insert(0,str(ROOT/'end25'))
from costs24 import allocate
from funding39 import run as settlements

def run():
    old=load('diagnostics35.json','a4bdd7e4f1444949c32dc2593f087034ecc560743d6de752bf12471adfae87b9')
    ref=load('findings40.json','1fd6c5d43f1a0da41325bd78da336d683281c1bab1b153520023bd2bcb36f0f1')
    fund=settlements()
    result={'overhead':allocate([])}
    for sym,name in [('ALGO','ALGO240'),('WLD','WLD')]:
        legs=[r for r in old['legs'] if r['symbol']==sym]
        gross=sum(-r['direction']*D(r['value']) for r in legs)
        fees=sum(D(r['value']) for r in legs)*(7 if sym=='ALGO' else 8)/10000
        impact=sum(D(r['impact']) for r in legs)
        pays=[r['mark_reference_lots'] for r in fund[name]['rows']]
        check(len(legs)==2*len(pays))
        proxy=gross-fees-sum(pays)
        stress=proxy-fees-impact-sum(max(p,0) for p in pays)
        for k,v in [('proxy',proxy),('stress',stress)]:
            check(abs(v-D(ref['books'][name][k]))<D('1e-12'))
        result[sym]=dict(count=len(pays),gross=gross,fees=fees,funding=sum(pays),
            impact_already_in_gross=impact,proxy=proxy,stress=stress,after_overhead=None)
    return result
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
