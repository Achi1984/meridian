"""Cross-check both offline calculations, emit matched signal rows only."""
from capital import read, report, eq, need, csv, sys, D
r=report()
p=read('verify175/result.json')
b=read('verify175/l2.json')
for k,x in p['portfolios'].items():
    y=r['paper'][k]
    for a,c in [('count','count'),('unique','starts'),('net','net'),('minimum','min_initial_at_exit'),('peak','peak')]:
        eq(x[a],y[c])
for k in ('120','240','120+240'):
    x=b['all' if '+' in k else k]
    y=r['l2_subset'][k]
    for a,c in [('count','count'),('net','net'),('minimum_initial_cash','min_initial'),('peak_entry_debit','peak')]:
        eq(x[a],y[c])
    if '+' not in k:eq(r['common_l2'][k],b[k+'_common']['net'])
eq(r['l2_subset']['120+240']['overlap_hours']*3600000,b['all']['overlap_ms'])
books={x['signal']:x for x in b['paired_starts']}
need(len(books)==4 and len(p['shared'])==len(r['matched'])==5,'coverage')
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow(['signal_vienna','paper120','paper240','delta240','l2_120','l2_240','delta240_l2'])
for x in r['matched']:
    t=x['time']
    for h in ('120','240'):eq(x['paper'+h],p['shared'][t]['net'+h])
    vals=[books[t][k] for k in ('net120','net240','diff240_120')] if t in books else ['NA']*3
    w.writerow([t,x['paper120'],x['paper240'],x['difference'],*vals])
