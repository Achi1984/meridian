"""Optional arithmetic checks against Claude and Copilot."""
import study310 as m
import equal_ref,alert_ref

raw=m.scaled
count=0


def check(items,budget):
    global count
    a=raw(items,budget)
    assert abs(a-equal_ref.scaled(items,budget))<1e-9
    count+=1
    return a


if __name__=='__main__':
    rows=[r for r in m.inputs() if r['name']!='Trend']
    alerts=m.events()
    for r in rows:
        for k in ('BTC',r['coin']+'USDT','proxy'):
            assert m.first(r,alerts[k])==alert_ref.first(r['start'],r['end'],r['side'],alerts[k])
    m.scaled=check
    list(m.pf(rows))
    print(len(rows)*3,'alarm decisions and',count,'size comparisons')
