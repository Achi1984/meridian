"""Operational attribution. No signals generated. No approval or execution path."""
from book import *
from collections import defaultdict
from statistics import median
import sys
sys.path.insert(0,str(root/'end85'))
from morning import mr,wld,near,run as prior
def timing():
    events=load('events40.json')['algo']
    last=load('proof/prev52.json')
    code=(root/'proof/algo.txt').read_bytes()
    require(hashlib.sha256(code).hexdigest()=='855faa96b484e302e8797c2dfcb95359fc05140b1bada57e62bd40a84a1fbf20','version')
    out=[]
    for r in load('receive52.json')['rows']:
        prev,=[p for p in last if p['run']==r['run']]
        e,=[x for x in events if x['n']==r['n'] and x['leg']=='entry']
        t=e['at']
        earliest=t+900000+90000
        require(json.loads(prev['state'])['next']==r['at']==t and t<r['inputs_by']<earliest<=e['cmd']<=e['result']==r['entry_print'],'clock')
        out.append(dict(n=r['n'],minimum_ms=earliest-t,remaining_ms=e['cmd']-earliest,
                        command_to_print_ms=e['result']-e['cmd'],total_ms=e['result']-t))
    require(len(out)==4,'count')
    return dict(rows=out,median_ms=median(x['total_ms'] for x in out))
def gold():
    out=[]
    for symbol,status in [('XAU/USD','active'),('XAU/USDT','paused')]:
        cfg=load('raw90/'+status+'.json')
        trades=[x for x in load('raw85/trades.json') if x['symbol']==symbol]
        require(len({x['openedAt'] for x in trades})==1 and all(x['demo'] and x['side']=='short' and x['fees']==0 for x in trades),'group')
        n=sum(x['quantity']*x['entryPrice'] for x in trades)
        margin=sum(x['quantity']*x['entryPrice']/x['leverage'] for x in trades)
        net=sum(x['realizedPnl'] for x in trades)
        require(near(net,n-sum(x['quantity']*x['exitPrice'] for x in trades)),'profit')
        out.append(dict(symbol=symbol,nominal=n,margin_proxy=margin,net=net,leverage=sorted({x['leverage'] for x in trades}),
                        fees_reported=0,actual_funding=None,config=cfg['updatedAt']))
    require('40.000 USD' in load('raw90/active.json')['body']['text'],'future limit')
    return dict(rows=out,active_multiple=out[0]['nominal']/40000)
def overlap():
    groups=defaultdict(list)
    spans=defaultdict(list)
    def add(coin,t,end,name):
        require(t<end<1798758000000 and name not in groups[coin,t],'duplicate')
        groups[coin,t].append(name)
        spans[coin].extend([(t,1),(end,-1)])
    for path in sorted((root/'raw80').glob('v12-*/*.json'))+sorted((root/'raw85/events').glob('*.json')):
        for e in json.loads(path.read_bytes()):
            if e['action']!='exit':continue
            if 'position' in e:
                add(e['coin'],e['position']['at'],e['at'],'v12-maker108')
            else:
                add(e.get('coin',path.parent.name.split('-')[1].upper()),e['at'],e['exit_time'],path.parent.name)
    require(sum(map(len,groups.values()))==73,'coverage')
    peak={}
    for coin,points in spans.items():
        current=peak[coin]=0
        for _,step in sorted(points):
            current+=step
            peak[coin]=max(peak[coin],current)
        require(current==0,'open')
    return dict(distinct=len(groups),peak=peak,shared=[(coin,t,names) for (coin,t),names in groups.items() if len(names)>1])
def update(d):
    previous={r['name']:r for r in prior()['accounts']}
    require(not d['capture_failed'] and len(previous)==len(d['accounts'])==25 and 1798431698558<=d['as_of_ms']<1798758000000,'scope')
    positions=defaultdict(list)
    for a in d['accounts']:
        b=previous.pop(a['branch'])
        require(a['health']=='fresh' and a['observed_ms']<=d['as_of_ms'] and b['closed']==a['closed'] and near(a['realized_net_usdt'],b['realized']) and near(a['equity_usdt']-a['initial_usdt'],a['total_net_usdt']),'changed ledger')
        if a['family']=='mr':
            data=load('raw90/'+a['branch']+'.json')
            mr(a,data)
            for x in data['positions'].values():
                positions[x['symbol'],x['side'],x['at'],x['qty'],x['entry']].append(a['branch'])
        else: require(not a['open'] and near(a['total_net_usdt'],b['marked']),'unsupported change')
    return dict(marked=sum(x['total_net_usdt'] for x in d['accounts']),positions=[(k,v) for k,v in positions.items()])
def run():
    return dict(algo=timing(),wld=quote(),wld_status=wld(load('raw90/wld-breakout-forward.json')),gold=gold(),
                risk=overlap(),current=update(load('raw90/report.json')),release=False)
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
