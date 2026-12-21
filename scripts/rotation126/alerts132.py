"""Signal visibility and separate timestamped BTC dominance providers."""
from bar120 import DAY

def dominance(now,request):
    def gecko(x):
        d=x['data']
        return d['market_cap_percentage']['btc'],d['updated_at']
    def paprika(x): return x['bitcoin_dominance_percentage'],x['last_updated']
    sources=[('CoinGecko','https://api.coingecko.com/api/v3/global',gecko),
             ('CoinPaprika','https://api.coinpaprika.com/v1/global',paprika)]
    for name,url,parse in sources:
        try:
            v,stamp=request(url,parse)
            value=float(v)
            t=int(stamp)*1000
            if 0<value<100 and 0<=now-t<DAY:
                return dict(global_share=value,provider=name,provider_ms=t)
        except (TypeError,KeyError,ValueError,OverflowError,OSError): pass
    return dict(global_share=None,provider='unavailable',provider_ms=None)

def enrich(b,previous):
    tests={'btc30':lambda x:x<0,'ethbtc30':lambda x:x>0,
           'breadth7':lambda x:x>=10,'beat_btc90':lambda x:x>=50}
    flags={k:test(b[k]) if b.get(k) is not None else None for k,test in tests.items()}
    active=all(flags.values()) and b.get('count',0)>=25
    if active!=b['watch']: raise ValueError('inconsistent early signal')
    continued=previous.get('watch') and previous.get('day') in (b['day'],b['day']-DAY)
    since=(previous.get('since') or previous['day']) if continued else b['day']
    return dict(b,criteria=flags,passed=sum(v is True for v in flags.values()),since=since if active else None)

def panel(b):
    labels=['BTC fällt über 30 Tage','ETH/BTC steigt über 30 Tage','Marktbreite steigt um ≥ 10 Pp.','Mindestens 50 % stärker als BTC']
    flags=b['criteria']
    marks={True:'✓',False:'✗',None:'?'}
    return '\n'.join(f"- {marks[v]} {label}" for label,v in zip(labels,flags.values()))
