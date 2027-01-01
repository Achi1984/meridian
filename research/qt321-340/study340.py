"""Reconcile previously specified accounts with strict OI decline."""
import sys
from pathlib import Path
from math import prod,isclose
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/d) for d in ('btc101-110','qt281-300')]
from audit110 import table,write
from wallet300 import align,account


def load():
    labels=table(root/'btc101-110/labels.csv')
    by={r['date']:r for r in labels}
    if len(by)!=len(labels) or any(r[k] not in ('0','1') for r in labels for k in ('down','back15')):
        raise ValueError('invalid label')
    def tagged(row):
        obs=by[row['date']]
        if obs['side']!=row['side'] or ('reason' in row and obs['reason']!=row['reason']):
            raise ValueError('event mismatch')
        return dict(row,confirmed=obs['down'])
    events=table(root/'btc81-90/events90.csv')
    if set(by)!={e['date'] for e in events}:
        raise ValueError('calendar')
    return by,align(list(map(tagged,events)),list(map(tagged,table(root/'btc81-90/portfolios.csv'))))


def fixed(rs):
    return 1000*prod(1+.01*r for r in rs)


def main():
    by,data=load()
    summary,tape,parts=[],[],[]
    for bp in (11,22):
        for arm in ('hold','confirmed'):
            total,rows=account(data,arm,bp)
            name='all' if arm=='hold' else 'oi_down'
            eligible=[r for r in rows if r['reason']!='filter']
            returns=[r['margin_return'] for r in eligible]
            if not isclose(fixed(returns),total['fixed_usdt']):
                raise ValueError('control')
            total.update(arm=name,prior_start=rows[0]['n_prior'],
                         without_best=fixed(sorted(returns)[:-1]) if returns else None)
            summary.append(total)
            nav=1000
            for r in rows:
                if not 0<=r['margin']<=nav*.01 or not isclose(r['notional'],3*r['margin']):
                    raise ValueError('cap')
                nav=r['equity']
                r.update(arm=name,down=r.pop('confirmed'),back15=by[str(r['date'])]['back15'])
                tape.append(r)
            if arm=='hold':
                for down in (0,1):
                    for back in ('0','1'):
                        a=[r for r in rows if r['down']==down and r['back15']==back]
                        for side in (0,1,-1):
                            v=[r['margin_return'] for r in a if not side or r['side']==side]
                            parts.append(dict(bp=bp,down=down,back15=back,side=side,n=len(v),
                                              wins=sum(x>0 for x in v),fixed_usdt=fixed(v) if v else None))
    write('accounts.csv',summary)
    write('ledger.csv',tape)
    write('parts.csv',parts)


if __name__=='__main__':
    main()
