"""M15.66. Attribute the paired D30 ledgers by UTC entry, before/after protection."""
import pandas as pd
import numpy as np

KEY = ['day', 'coin', 'age']


def compare(base, guard):
    for frame in (base, guard):
        if not (frame.day.lt('2026-11-26') & (frame.age == 30) &
                (frame.side == -1) & np.isfinite(frame.net)).all():
            raise ValueError('Expected historical D30 shorts')
    cols = KEY + ['hour', 'reason', 'net']
    t = base[cols].merge(guard[cols], on=KEY, how='outer', validate='one_to_one',
                         suffixes=('_base', '_guard'), indicator=True)
    t = t[t.day >= '2025-01-01'].sort_values(KEY).copy()
    t['delta'] = t.net_guard.fillna(0) - t.net_base.fillna(0)
    t['event'] = np.select([t._merge == 'left_only', t._merge == 'right_only',
                            t.reason_guard == 'warning'],
                           ['missing', 'new', 'direct'], default='same')
    if (t.loc[t.event == 'same', 'delta'] != 0).any():
        raise ValueError('Unexpected P&L change without warning')
    t['avoided_stop'] = (t.event == 'direct') & (t.reason_base == 'stop')
    t['clipped'] = (t.event == 'direct') & (t.net_base > 0) & (t.delta < 0)
    records = []
    for year in ('2025', '2026'):
        for period, end in [('available', '12'), ('jan_aug', '08')]:
            g = t[t.day.str.startswith(year) & (t.day.str[5:7] <= end)]
            delta = g.net_guard.sum() - g.net_base.sum()
            record = dict(year=year, period=period, n_base=g.net_base.count(),
                          n_guard=g.net_guard.count(), net_base=g.net_base.sum(),
                          net_guard=g.net_guard.sum(), delta=delta)
            direct = g.event == 'direct'
            for name, mask in [('direct', direct), ('avoided_stop', g.avoided_stop),
                               ('clipped', g.clipped), ('new', g.event == 'new'),
                               ('missing', g.event == 'missing')]:
                record[name] = mask.sum()
                record[name + '_delta'] = g.loc[mask, 'delta'].sum()
            total = sum(record[k+'_delta'] for k in ('direct', 'new', 'missing'))
            np.testing.assert_allclose(delta, total, atol=1e-7, rtol=0)
            top = g[g.delta > 0].nlargest(1, 'delta')
            best = top.delta.sum()
            records.append(dict(**record, best_coin='' if top.empty else top.coin.iloc[0],
                                best_delta=best, residual=delta-best))
    return t[t.event != 'same'].drop(columns='_merge'), pd.DataFrame(records)


def analyze():
    details, effects = compare(pd.read_csv('../m1565/main_d30.csv'),
                               pd.read_csv('../m1565/main_guard30.csv'))
    details.to_csv('attribution.csv', index=False, float_format='%.8f')
    effects.to_csv('effects.csv', index=False, float_format='%.8f')
    return details, effects


if __name__ == '__main__':
    analyze()
