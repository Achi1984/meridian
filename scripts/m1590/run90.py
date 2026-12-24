"""M15.81-84, 88 and 89, plan #2513. Usage: python run90.py DAYS RAW1580"""
from common90 import *
from engine80 import _pack

days, core, hold = setup(sys.argv[1], sys.argv[2])
wv = vol_weights(days, core, core)
base, row70 = report('M15.70', plain, core)
z77, row77 = report('M15.77', plain, core, wv)
LEVEL = 99.
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 60)
by = {(e.coin, e.day): e for e in core}

def versus(z, ref=base, scale=False, level=LEVEL):
    k = ref['size'].sum() / z['size'].sum() if scale else 1.
    return interval(weekly(z) * k - weekly(ref), level)

# ---- M15.81
rec = []
for t in base.itertuples():
    e = by[t.coin, t.day]; s, p0 = e.side, e.ohlc[0, 0]
    n = max(1, min(t.hour, 120))
    fav = (e.ohlc[:n, 1].max() if s == 1 else e.ohlc[:n, 2].min()) / p0
    adv = (e.ohlc[:n, 2].min() if s == 1 else e.ohlc[:n, 1].max()) / p0
    ret = lambda h: s * (e.ohlc[h, 0] / p0 - 1) if h < len(e.ohlc) and np.isfinite(e.ohlc[h, 0]) else np.nan
    rec.append(dict(coin=t.coin, day=t.day, side=s, reason=t.reason, hour=t.hour, net=t.net, exit_ret=t.price / t.size,
                    best=s * (fav - 1), worst=s * (adv - 1), r120=ret(120), r240=ret(240), r480=ret(480)))
a = pd.DataFrame(rec); a['win'] = a.net > 0; save(a, 'exits')
g = []
for (s, why, w), x in a.groupby(['side', 'reason', 'win']):
    g.append(dict(side=s, reason=why, win=w, n=len(x), net=x.net.sum(), exit_ret=100 * x.exit_ret.mean(), best=100 * x.best.mean(), worst=100 * x.worst.mean(),
                  after240=100 * (x.r240 - x.exit_ret).mean(), after480=100 * (x.r480 - x.exit_ret).mean(), after240_median=100 * (x.r240 - x.exit_ret).median(),
                  r120_positive=100 * (x.r120 > 0).mean(), r120=100 * x.r120.mean()))
save(g, 'exit_groups'); print(pd.DataFrame(g).round(1).to_string(index=False))

# ---- M15.82
from check1590.reference import extend_short, runner_signal, auc
missing = []
def hold_short(e, net, bp, slip, credit, marks):
    if e.side == 1 or net <= 0: return None
    entry, fee, m, c = e.ohlc[0, 0], bp / 1e4, list(marks), credit
    for h in range(120, 241):
        if h >= len(e.ohlc) or not np.isfinite(e.ohlc[h]).all() or not np.isfinite(e.fund[h]):
            missing.append((e.coin, e.day)); return None
        if h > 120: c += e.fund[h]
        o, hi, _, _ = e.ohlc[h]
        m.append(1 - o / entry + c - fee)
        if h == 240 or hi >= entry:
            px, why = (o, 'expiry') if h == 240 else (max(o, entry), 'breakeven')
            if len(e.ohlc) > 240 and np.isfinite(e.ohlc[120:241]).all():
                ref = extend_short(entry, e.ohlc[120:240].tolist(), e.ohlc[240, 0])
                assert (ref[0], ref[2]) == (h, why) and abs(ref[1] - px) < 1e-12
            if why == 'breakeven':
                px *= 1 + slip / 1e4
                m.append(1 - px / entry + c - fee - fee * px / entry)
            else:
                m[-1] -= fee * px / entry
            return _pack(m, h, px / entry, -1, c, fee, why)
z82, r82 = report('M15.82', lambda e, bp, s: simulate(e, bp, s, e.guard, hold_short), core)
r82.update(versus(z82)); print('82 missing', len(set(missing)), z82.reason.value_counts().to_dict())
z82.to_csv('ledger_82.csv', index=False, float_format='%.8f')

# ---- M15.83
def features(e):
    f = lambda j: op(days, e, -j)
    v = volatility(days, e)
    lg = lambda x: math.log(x) if np.isfinite(x) and x > 0 else np.nan
    return [e.age == 30, e.side == 1, v if v else np.nan, lg(f(1) / f(4)), lg(f(1) / f(e.age - 1)), e.extra['funding'], e.extra['oi'],
            lg(e.volume), lg(e.depth), e.phase == 'up', e.phase == 'down']
X = np.array([features(e) for e in core], float)
res = [plain(e, 7, 0) for e in core]
y = np.array([r['net'] < 0 for r in res], float)
end = np.array([e.start + r['hour'] for e, r in zip(core, res)])
def fit(A, t):
    A1 = np.c_[np.ones(len(A)), A]; w = np.zeros(A1.shape[1]); pen = np.r_[0, np.ones(A.shape[1])]
    for _ in range(100):
        p = 1 / (1 + np.exp(-A1 @ w)); step = np.linalg.solve((A1 * (p * (1 - p))[:, None]).T @ A1 + np.diag(pen), A1.T @ (p - t) + pen * w); w -= step
        if np.abs(step).max() < 1e-10: break
    return w
quarter = pd.PeriodIndex([e.day for e in core], freq='Q')
score, skip = np.full(len(core), np.nan), set()
for q in quarter.unique():
    t = np.flatnonzero(quarter == q); tr = end < (q.start_time - T0).days * 24
    if tr.sum() < 100: continue
    med = np.nanmedian(X[tr], 0); A = np.where(np.isnan(X), med, X); mu, sd = A[tr].mean(0), A[tr].std(0); sd[sd == 0] = 1; A = (A - mu) / sd
    w = fit(A[tr], y[tr]); p = 1 / (1 + np.exp(-(w[0] + A @ w[1:]))); score[t] = p[t]; cut = np.percentile(p[tr], 80)
    skip |= {(core[i].coin, core[i].day) for i in t if p[i] > cut}
ok = np.isfinite(score)
print('83 AUC out of sample', auc(score[ok].tolist(), y[ok].astype(int).tolist()), 'n', ok.sum(), 'skipped', len(skip))
save([dict(coin=e.coin, day=e.day, score=s, loss=int(l), net=250 * r['net'], skipped=(e.coin, e.day) in skip) for e, s, l, r in zip(core, score, y, res)], 'loss_scores')
sk = pd.read_csv('loss_scores.csv'); print(sk[sk.score.notna()].groupby('skipped').net.agg(['size', 'mean', 'sum']), sk[sk.score.notna()].groupby('skipped').loss.mean())
z83, r83 = report('M15.83', plain, [e for e in core if (e.coin, e.day) not in skip]); r83.update(versus(z83)); r83['auc'] = auc(score[ok].tolist(), y[ok].astype(int).tolist())
z83.to_csv('ledger_83.csv', index=False, float_format='%.8f')

# ---- M15.84: result in units of the full 250 USDT slot, `used` = filled share
used = {}
def two_step(e, bp, slip):
    if e.side == 1: used[e.coin, e.day] = 1.; return plain(e, bp, slip)
    first = plain(e, bp, slip)
    # Known at the open of hour 24: first half still open, no planned exit, price below entry.
    fill = first['hour'] >= 24 and e.guard > 24 and e.ohlc[24, 0] < e.ohlc[0, 0]
    used[e.coin, e.day] = 1. if fill else .5
    if not fill:
        return dict(first, **{k: first[k] / 2 for k in ('marks', 'price', 'credit', 'fees', 'net')})
    f = e.fund[24:121] * e.ohlc[0, 0] / e.ohlc[24, 0]; f[0] = 0
    late = Event(e.coin, e.day, e.age, -1, 120, e.ohlc[24:121].copy(), f, 0., extra=dict(exit=e.extra['exit']))
    second = simulate_short_horizon(late, bp, slip, e.guard - 24)
    n = max(len(first['marks']), 24 + len(second['marks']))
    a1 = np.pad(first['marks'], (0, n - len(first['marks'])), mode='edge'); b1 = np.r_[np.zeros(24), second['marks']]; b1 = np.pad(b1, (0, n - len(b1)), mode='edge')
    out = {k: (first[k] + second[k]) / 2 for k in ('price', 'credit', 'fees', 'net')}
    return dict(out, marks=(a1 + b1) / 2, hour=max(first['hour'], 24 + second['hour']), reason=first['reason'], parts=0)
def simulate_short_horizon(e, bp, slip, last):
    """Second tranche: 96 hours at most, own 10 % net cap, `last` = planned exit hour."""
    e.ohlc = np.vstack([e.ohlc[:96], np.repeat([[e.extra['exit']] * 4], 25, 0)]); e.fund = np.r_[e.fund[:97], np.zeros(24)]
    return simulate(e, bp, slip, min(last, 96))
z84, r84 = report('M15.84', two_step, core)
for e in core: two_step(e, 7, 0)          # filled shares of the normal cost run
z84['size'] *= [used[k] for k in zip(z84.coin, z84.day)]
r84['per1000'] = 1000 * z84.net.sum() / z84['size'].sum(); r84.update(versus(z84, scale=True)); r84['notional'] = z84['size'].sum() / base['size'].sum()
print('84 filled share of shorts', np.mean([used[k] == 1 for k in zip(z84.coin, z84.day)]))
z84.to_csv('ledger_84.csv', index=False, float_format='%.8f')

# ---- M15.88
adopted = [k for k, r in (('82', r82), ('83', r83), ('84', r84)) if r['low'] > 0]
print('modules with positive lower bound:', adopted)
assert not adopted, 'extend K1 as registered'
zk, rk = report('K1', only_short, core, wv); rk.update(versus(zk, scale=True))
zk.to_csv('ledger_K1.csv', index=False, float_format='%.8f')
rows = [row70, dict(row77, **versus(z77, scale=True, level=95.)), r82, r83, r84, rk]
save(rows, 'summary'); print(pd.DataFrame(rows).round(2).to_string(index=False))

wh = vol_weights(days, core, hold); out = []
for name, w, f in [('M15.70', None, plain), ('M15.77', wh, plain), ('M15.73', None, only_short), ('K1', wh, only_short)]:
    for scope, ev in [('all', hold), ('after_0910', [e for e in hold if e.day > '2026-09-10'])]:
        z, r = report(name, f, ev, w); x = z.net.to_numpy(); b = np.random.default_rng(1520).choice(x, (5000, len(x))).mean(1)
        out.append(dict(scope=scope, mean=x.mean(), mean_low=np.percentile(b, 2.5), mean_high=np.percentile(b, 97.5), **r))
save(out, 'held_back'); print(pd.DataFrame(out)[['scope', 'rule', 'n', 'net', 'dd', 'harsh', 'ex_pct', 'mean', 'mean_low', 'mean_high']].round(2).to_string(index=False))

# ---- M15.89
def shifted(e):
    """Entry one hour later at the next open; all exits keep their clock time."""
    a = e.ohlc[1:122].copy(); f = e.fund[1:122] * e.ohlc[0, 0] / a[0, 0]; f[0] = 0; f[120] = 0
    a = np.vstack([a[:119], np.repeat([[e.extra['exit']] * 4], 2, 0)])
    return Event(e.coin, e.day, e.age, e.side, min(120, e.guard - 1 if e.guard < 120 else 120), a, f, e.volume, extra=dict(e.extra))
def bad_funding(e):
    f = np.where(-e.side * e.fund > 0, 0, 2 * e.fund)
    return Event(e.coin, e.day, e.age, e.side, e.guard, e.ohlc, f, e.volume, extra=e.extra)
cases = {'normal': (lambda e: e, 7, 0), 'entry_1h_late': (shifted, 7, 0), 'stop_200bp': (lambda e: e, 7, 200),
         'bad_funding': (bad_funding, 7, 0), 'double_cost': (lambda e: e, 14, 0), 'all': (lambda e: shifted(bad_funding(e)), 14, 200)}
ext = []
for name, f, w in [('M15.70', plain, {}), ('M15.71', thirds, {}), ('M15.73', only_short, {}), ('M15.77', plain, wv), ('K1', only_short, wv)]:
    for case, (tr, bp, slip) in cases.items():
        items = []
        for e in core:
            x = tr(e); r = f(x, bp, slip)
            items.append((e, r, w.get((e.coin, e.day), 1.)))
        z, dd = account(items, bp); g = z.net[z.net > 0].sort_values(ascending=False)
        ext.append(dict(rule=name, case=case, n=len(z), net=z.net.sum(), dd=dd, ex_pct=z.net.sum() - g.iloc[:-(-len(z) // 20)].sum()))
save(ext, 'extreme'); t = pd.DataFrame(ext); print(t.pivot(index='case', columns='rule', values='net').round(0)); print(t.pivot(index='case', columns='rule', values='ex_pct').round(0)); print(t.pivot(index='case', columns='rule', values='dd').round(1))
