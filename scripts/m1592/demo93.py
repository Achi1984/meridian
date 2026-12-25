"""M15.93: closed cubrik demo trades after assumed costs. Read only, exported 25.12.2026."""
import pandas as pd
T = [('Aurum', 'cfd', 77, 3644.98, 3645.12, -10.78), ('Aurum', 'cfd', 33, 3644.98, 3597.75, 1558.59),
     ('D2', 'perp', 6100, .7319, .7915, -363.56), ('D2', 'perp', 78463, .04402, .05006, -473.91652), ('D2', 'perp', 61, 54.774, 60.108, -325.374),
     ('Full Risk (pausiert)', 'perp', 111.783, 3709.27, 3709.59, -35.77056), ('Full Risk (pausiert)', 'perp', 47.907, 3709.27, 3669.63, 1899.03348), ('Full Risk (pausiert)', 'perp', 3.73, 3709.27, 3711.83, -9.5488),
     ('MT', 'perp', .97, 717.34, 732.39, -14.5985), ('MT', 'perp', .68, 664.07, 665.41, -.9112), ('MT', 'perp', .97, 716.71, 717.7, -.9603), ('MT', 'perp', 4.09, 81.07, 81.1, .1227),
     ('MT', 'perp', 22.155, 43.15, 43.32, -3.76635), ('MT', 'perp', .474, 3662.57, 3677.78, -7.20954), ('MT', 'perp', 11.08, 57.71, 58.13, -4.6536), ('MT', 'perp', .461, 1478.55, 1496.77, -8.39942), ('MT', 'perp', .015, 45690.2, 46103.9, -6.2055)]
x = pd.DataFrame(T, columns=['agent', 'kind', 'qty', 'entry', 'exit', 'booked'])
x['turnover'] = x.qty * (x.entry + x.exit)
g = x.groupby(['agent', 'kind']).agg(trades=('qty', 'size'), booked=('booked', 'sum'), turnover=('turnover', 'sum')).reset_index()
for bp in (1, 3, 5, 7):
    use = g.kind.eq('cfd') if bp in (1, 3) else g.kind.notna() if bp == 5 else g.kind.eq('perp')
    g[f'net_{bp}bp'] = (g.booked - g.turnover * bp / 1e4).where(use)
assert abs(g.booked.sum() - 2192.09) < .01
g.to_csv('demo_costs.csv', index=False, float_format='%.2f'); print(g.round(0).to_string(index=False))
