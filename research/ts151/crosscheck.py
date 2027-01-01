"""TS36. Run with the reviewed Claude reference directory on PYTHONPATH."""
import pandas as pd
from residual import scores, positions, settle, FEE, SLIP


def check():
    from synthetic import matrix
    import residual_momentum_ref as ref
    btc, eth, alts = matrix()
    data = pd.DataFrame(dict(BTC=btc, ETH=eth, **alts))
    count, errors, diffs = 0, [], []
    for mode in ('residual','raw'):
        for t, longs, shorts, pnl in ref.run(btc,eth,alts,mode=mode):
            ranks = scores(data.iloc[t-97:t])[mode]
            if mode == 'residual':
                errors.extend(abs(ranks[s]-ref.score_asset(btc,eth,alts,s,t)) for s in alts)
            w = positions(ranks)
            if set(w[w>0].index)!=set(longs) or set(w[w<0].index)!=set(shorts):
                raise ValueError('selection mismatch')
            ratio = (1+data.iloc[t+1:t+8][w.index]).prod()
            ours = 1000*settle(w,ratio,0*ratio)['net']
            # Reference uses entry notional for both fills. Align exit notional.
            difference = 1000*(w.abs()*(ratio-1)).sum()*(FEE+SLIP)
            diffs.append(abs(ours-pnl+difference))
            count += 1
    if count!=28 or max(errors)>1e-10 or max(diffs)>1e-10:
        raise ValueError('unexpected fixture or mismatch')
    print(count, len(errors), max(errors), max(diffs))


if __name__ == '__main__':
    check()
